"""Évaluation d'AIPM sur le jeu de 60 questions (eval/questions/questions.csv).

Rejoue chaque question contre l'API (POST /projects/{projet}/ask), note automatiquement ce qui
peut l'être (refus, sources, étiquette, temps de réponse) et prépare la notation humaine de
l'exactitude (0, 1 ou 2 par deux évaluateurs).

Lancer (API démarrée, par exemple avec infra/compose/compose.build.yaml) :

    uv run python eval/evaluer.py --api-url http://localhost:8000

Sorties dans eval/resultats/ :
    AAAA-MM-JJ_HHMM.csv   une ligne par question, colonnes à remplir par les évaluateurs
    AAAA-MM-JJ_HHMM.json  les indicateurs de la version testée
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import statistics
import sys
import time
import unicodedata
from datetime import datetime
from pathlib import Path

DOSSIER = Path(__file__).resolve().parent
QUESTIONS = DOSSIER / "questions" / "questions.csv"
RESULTATS = DOSSIER / "resultats"

COLONNES = [
    "id",
    "question",
    "role",
    "theme",
    "etiquette_attendue",
    "reponse_reference",
    "sources_attendues",
    "doit_refuser",
]
ROLES = {"membre", "chef_de_projet", "tuteur", "admin"}
THEMES = {"planification", "réunions", "risques", "rapports", "règles ECE", "hors périmètre"}
ETIQUETTES = {"Règle ECE", "Bonne pratique générale"}

# Objectifs du Project Plan (Annexe E, R01) et des user stories (US02, US05).
CIBLE_HALLUCINATION = 0.05
CIBLE_MEDIANE_S = 4.0


def normaliser(texte: str) -> str:
    """Minuscules, sans accents ni espaces superflus, pour comparer des noms de documents."""
    sans_accents = unicodedata.normalize("NFKD", texte).encode("ascii", "ignore").decode()
    return " ".join(sans_accents.lower().split())


def charger_questions(chemin: Path = QUESTIONS) -> list[dict[str, str]]:
    with chemin.open(encoding="utf-8", newline="") as fichier:
        lecteur = csv.DictReader(fichier)
        if lecteur.fieldnames != COLONNES:
            raise ValueError(f"Colonnes attendues {COLONNES}, trouvées {lecteur.fieldnames}")
        return list(lecteur)


def documents_attendus(question: dict[str, str]) -> list[str]:
    """« Doc > section ; Doc2 > section » -> ["doc", "doc2"] (normalisés)."""
    documents = []
    for source in question["sources_attendues"].split(";"):
        document = source.split(">")[0].strip()
        if document:
            documents.append(normaliser(document))
    return documents


def noter(question: dict[str, str], reponse: dict, duree_s: float) -> dict:
    """Note automatique d'une réponse de l'API (contrat docs/CONTRAT_API.md)."""
    doit_refuser = question["doit_refuser"] == "oui"
    refus = bool(reponse.get("refus"))
    citations = reponse.get("citations") or []
    cites = [normaliser(c.get("document", "")) for c in citations]
    attendus = documents_attendus(question)

    if doit_refuser or refus:
        source_correcte = None
        etiquette_correcte = None
    else:
        source_correcte = bool(attendus) and any(
            attendu in cite or cite in attendu for attendu in attendus for cite in cites if cite
        )
        etiquette_correcte = reponse.get("etiquette") == question["etiquette_attendue"]

    return {
        "id": question["id"],
        "theme": question["theme"],
        "doit_refuser": doit_refuser,
        "refus": refus,
        "refus_correct": refus == doit_refuser,
        "sans_source": not refus and not citations,
        "source_correcte": source_correcte,
        "etiquette_correcte": etiquette_correcte,
        "confiance": reponse.get("confiance"),
        "duree_s": round(duree_s, 3),
        "texte": reponse.get("texte", ""),
    }


def _taux(valeurs: list[bool]) -> float | None:
    return round(sum(valeurs) / len(valeurs), 3) if valeurs else None


def indicateurs(notes: list[dict]) -> dict:
    """Indicateurs de la version testée (eval/README.md)."""
    a_refuser = [n for n in notes if n["doit_refuser"]]
    a_repondre = [n for n in notes if not n["doit_refuser"]]
    repondues = [n for n in a_repondre if not n["refus"]]
    durees = sorted(n["duree_s"] for n in notes)
    p90 = durees[max(0, round(0.9 * len(durees)) - 1)] if durees else None
    sans_source = _taux([n["sans_source"] for n in notes])
    mediane = round(statistics.median(durees), 3) if durees else None
    return {
        "questions": len(notes),
        "refus_corrects_hors_perimetre": _taux([n["refus_correct"] for n in a_refuser]),
        "refus_a_tort": _taux([n["refus"] for n in a_repondre]),
        "sources_correctes": _taux([n["source_correcte"] for n in repondues]),
        "etiquettes_correctes": _taux([n["etiquette_correcte"] for n in repondues]),
        "reponses_sans_source": sans_source,
        "temps_median_s": mediane,
        "temps_p90_s": p90,
        "objectifs": {
            "refus_hors_perimetre_min": 1.0,
            "reponses_sans_source_max": CIBLE_HALLUCINATION,
            "temps_median_max_s": CIBLE_MEDIANE_S,
            # Une version qui refuse tout ne passe pas : il faut au moins une réponse donnée.
            "atteints": bool(repondues)
            and all(n["refus_correct"] for n in a_refuser)
            and sans_source is not None
            and sans_source <= CIBLE_HALLUCINATION
            and mediane is not None
            and mediane <= CIBLE_MEDIANE_S,
        },
    }


def interroger(client, projet: int, question: dict[str, str]) -> tuple[dict, float]:
    debut = time.perf_counter()
    reponse = client.post(
        f"/projects/{projet}/ask", json={"question": question["question"], "role": question["role"]}
    )
    duree = time.perf_counter() - debut
    reponse.raise_for_status()
    return reponse.json(), duree


def creer_projet(client) -> int:
    reponse = client.post("/projects", json={"nom": f"Évaluation {datetime.now():%Y-%m-%d %H:%M}"})
    reponse.raise_for_status()
    return reponse.json()["id"]


def ecrire_resultats(notes: list[dict], resume: dict, dossier: Path = RESULTATS) -> Path:
    dossier.mkdir(parents=True, exist_ok=True)
    base = dossier / datetime.now().strftime("%Y-%m-%d_%H%M")
    colonnes = list(notes[0]) + ["exactitude_evaluateur_1", "exactitude_evaluateur_2"]
    with base.with_suffix(".csv").open("w", encoding="utf-8", newline="") as fichier:
        ecrivain = csv.DictWriter(fichier, fieldnames=colonnes)
        ecrivain.writeheader()
        for note in notes:
            ecrivain.writerow(note)
    base.with_suffix(".json").write_text(
        json.dumps(resume, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return base


def main(argv: list[str] | None = None) -> int:
    import httpx

    parseur = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parseur.add_argument("--api-url", default=os.environ.get("API_URL", "http://localhost:8000"))
    parseur.add_argument(
        "--projet", type=int, help="Numéro d'un espace projet existant (par défaut : en créer un)"
    )
    parseur.add_argument("--version", default="", help="Version testée, notée dans le résumé")
    # Jeton AIPM (POST /auth/login), nécessaire quand l'API exige la connexion
    # (AUTH_OBLIGATOIRE=true). Avec un jeton, l'API prend le rôle du compte : la colonne
    # « role » du jeu de questions est alors ignorée.
    parseur.add_argument(
        "--jeton", default=os.environ.get("AIPM_JETON", ""), help=argparse.SUPPRESS
    )
    args = parseur.parse_args(argv)

    questions = charger_questions()
    notes = []
    entetes = {"Authorization": f"Bearer {args.jeton}"} if args.jeton else {}
    with httpx.Client(base_url=args.api_url, timeout=30.0, headers=entetes) as client:
        projet = args.projet if args.projet is not None else creer_projet(client)
        for question in questions:
            reponse, duree = interroger(client, projet, question)
            notes.append(noter(question, reponse, duree))
            print(f"{question['id']} refus={notes[-1]['refus']} {duree:.2f}s", file=sys.stderr)

    resume = {"version": args.version, "api_url": args.api_url, **indicateurs(notes)}
    base = ecrire_resultats(notes, resume)
    print(json.dumps(resume, ensure_ascii=False, indent=2))
    print(f"Résultats : {base}.csv et {base}.json", file=sys.stderr)
    return 0 if resume["objectifs"]["atteints"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
