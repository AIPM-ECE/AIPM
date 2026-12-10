"""Mesure de la recherche sur le jeu de questions : uv run python eval/mesurer_recherche.py

Pour chaque question, le rang de la première source attendue parmi les k chunks trouvés.
- hit@1 / hit@k : part des questions dont la bonne source est 1re / dans les k ;
- MRR : moyenne de 1 / rang (1 = toujours premier) ;
- pour les questions hors périmètre, le meilleur score : il doit rester sous celui des
  vraies questions pour qu'un seuil de confiance puisse les refuser.
"""

import argparse
import csv
from pathlib import Path

from sqlalchemy import create_engine

from aipm_agents.config import Reglages
from aipm_agents.recherche import RecherchePgvector
from aipm_agents.reponse import reference
from aipm_agents.vecteurs import EncodeurE5

QUESTIONS = Path(__file__).parent / "questions" / "questions.csv"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("-k", type=int, default=5)
    parser.add_argument("--fichier", type=Path, default=QUESTIONS)
    args = parser.parse_args()

    reglages = Reglages()
    recherche = RecherchePgvector(
        create_engine(reglages.database_url), EncodeurE5(reglages.modele_embedding)
    )
    with args.fichier.open(encoding="utf-8") as f:
        questions = list(csv.DictReader(f))

    rangs, scores_utiles, scores_hors_sujet = [], [], []
    for q in questions:
        trouves = recherche.chercher(q["question"], "", q["role"], args.k)
        meilleur = max((p.score for p in trouves), default=0.0)
        if q["doit_refuser"] == "oui":
            scores_hors_sujet.append(meilleur)
            print(f"🚫 {q['id']} meilleur score {meilleur:.3f}  {q['question']}")
            continue
        attendues = [a.strip() for a in q["sources_attendues"].split(";") if a.strip()]
        rang = next(
            (i for i, p in enumerate(trouves, 1) if any(a in reference(p) for a in attendues)),
            None,
        )
        rangs.append(rang)
        scores_utiles.append(meilleur)
        etat = f"✅ rang {rang}" if rang else "❌ absent"
        print(f"{etat:<10} {q['id']} {q['question']}")

    n = len(rangs)
    print(f"\nhit@1 : {sum(r == 1 for r in rangs)}/{n}")
    print(f"hit@{args.k} : {sum(r is not None for r in rangs)}/{n}")
    print(f"MRR   : {sum(1 / r for r in rangs if r) / n:.2f}")
    if scores_hors_sujet:
        print(
            f"Score hors sujet max {max(scores_hors_sujet):.3f} / "
            f"score utile min {min(scores_utiles):.3f} "
            f"({'séparables' if max(scores_hors_sujet) < min(scores_utiles) else 'non séparables'})"
        )


if __name__ == "__main__":
    main()
