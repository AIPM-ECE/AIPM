"""Notes humaines : la qualité des réponses, jugée par l'équipe (pas seulement le routage).

1. python -m eval.notes preparer   -> eval/notes_humaines.csv : 20 réponses tirées du dernier test
                                      complet (--llm), réparties entre les agents, à noter de 1 à 5.
2. Chaque membre remplit les colonnes justesse, sources, utilite (voir docs/grille_notation.md).
3. python -m eval.notes bilan      -> moyennes par agent et par critère, à montrer au jury.
4. python -m eval.notes retours    -> bilan des 👍 / 👎 laissés dans l'appli (tests utilisateurs).
"""

from __future__ import annotations

import csv
import json
import random
import sys
from collections import defaultdict
from pathlib import Path

RESULTATS = Path(__file__).parent / "results"
GRILLE = Path(__file__).parent / "notes_humaines.csv"
CRITERES = ["justesse", "sources", "utilite"]
COLONNES = ["id", "question", "agent", "reponse", *CRITERES, "commentaire", "noteur"]


def preparer(n: int = 20) -> None:
    complets = [
        f
        for f in sorted(RESULTATS.glob("agents_*.csv"), reverse=True)
        if "reponse" in (csv.DictReader(f.open(encoding="utf-8-sig")).fieldnames or [])
    ]
    if not complets:
        sys.exit("Aucun test complet : lancer d'abord python -m eval.run_eval_agents --llm")
    lignes = [
        l
        for l in csv.DictReader(complets[0].open(encoding="utf-8-sig"))
        if l["agent_obtenu"] != "Hors sujet"
    ]
    par_agent = defaultdict(list)
    for l in lignes:
        par_agent[l["agent_obtenu"].split(" + ")[0]].append(l)
    hasard = random.Random(18122026)  # même tirage à chaque fois
    choix, i = [], 0
    while len(choix) < min(n, len(lignes)):  # tour à tour dans chaque agent : tous sont représentés
        for agent in sorted(par_agent):
            if par_agent[agent] and len(choix) < n:
                choix.append(par_agent[agent].pop(hasard.randrange(len(par_agent[agent]))))
        i += 1
    if GRILLE.exists() and any(
        r.get("justesse") for r in csv.DictReader(GRILLE.open(encoding="utf-8-sig"))
    ):
        sys.exit(
            f"{GRILLE.name} contient déjà des notes : le renommer avant d'en préparer une nouvelle."
        )
    with GRILLE.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=COLONNES, delimiter=";")
        w.writeheader()
        for l in choix:
            w.writerow(
                {
                    "id": l["id"],
                    "question": l["question"],
                    "agent": l["agent_obtenu"],
                    "reponse": l["reponse"],
                }
            )
    print(f"{len(choix)} réponses à noter dans {GRILLE} (tiré de {complets[0].name}).")
    print("Ouvrir avec Excel (séparateur ;), noter de 1 à 5, voir docs/grille_notation.md.")


def bilan() -> None:
    if not GRILLE.exists():
        sys.exit("Pas de grille : python -m eval.notes preparer")
    notes = [
        l
        for l in csv.DictReader(GRILLE.open(encoding="utf-8-sig"), delimiter=";")
        if all((l.get(c) or "").strip() for c in CRITERES)
    ]
    if not notes:
        sys.exit("Aucune ligne entièrement notée pour l'instant.")
    par_agent = defaultdict(list)
    for l in notes:
        par_agent[l["agent"].split(" + ")[0]].append(l)
    print(f"{len(notes)} réponses notées\n")
    print(f"{'Agent':22}" + "".join(f"{c:>11}" for c in CRITERES) + f"{'note >= 4':>12}")
    for agent, ls in sorted(par_agent.items()) + [("TOTAL", notes)]:
        moyennes = [sum(float(l[c].replace(",", ".")) for l in ls) / len(ls) for c in CRITERES]
        bons = sum(1 for l in ls if min(float(l[c].replace(",", ".")) for c in CRITERES) >= 4)
        print(f"{agent:22}" + "".join(f"{m:>11.1f}" for m in moyennes) + f"{bons:>8}/{len(ls)}")


def retours() -> None:
    from aipm import config

    if not config.FEEDBACK_FILE.exists():
        sys.exit("Aucun avis enregistré pour l'instant.")
    avis = [json.loads(l) for l in config.FEEDBACK_FILE.open(encoding="utf-8") if l.strip()]
    par_agent = defaultdict(lambda: [0, 0])
    for a in avis:
        par_agent[a.get("tache", "?")][0 if a["note"] == "utile" else 1] += 1
    print(f"{len(avis)} avis\n{'Agent':22}{'utile':>8}{'pas utile':>11}")
    for agent, (oui, non) in sorted(par_agent.items()):
        print(f"{agent:22}{oui:>8}{non:>11}")
    mauvais = [a for a in avis if a["note"] != "utile"][-10:]
    if mauvais:
        print(
            "\nDernières réponses jugées pas utiles (à corriger : fiche manquante, mauvais agent…) :"
        )
        for a in mauvais:
            print(f"- [{a.get('tache')}] {a['question'][:90]}")


if __name__ == "__main__":
    {"preparer": preparer, "bilan": bilan, "retours": retours}.get(
        (sys.argv[1:] or ["?"])[0], lambda: sys.exit(__doc__)
    )()
