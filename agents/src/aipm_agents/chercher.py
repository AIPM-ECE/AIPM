"""Poser une question à la base et voir les chunks trouvés, sans LLM.

Lancer : uv run python -m aipm_agents.chercher "Comment identifier les risques ?"
Sert à vérifier ce que l'agent trouve et à régler le seuil de confiance.
"""

import argparse

from sqlalchemy import create_engine

from aipm_agents.config import Reglages
from aipm_agents.recherche import RecherchePgvector
from aipm_agents.reponse import reference
from aipm_agents.vecteurs import EncodeurE5


def main() -> None:
    parser = argparse.ArgumentParser(description="Affiche les chunks les plus proches.")
    parser.add_argument("questions", nargs="+", help="une ou plusieurs questions")
    parser.add_argument("-k", type=int, default=5, help="nombre de chunks (5 par défaut)")
    parser.add_argument("--projet", default="", help="identifiant du projet (sources privées)")
    args = parser.parse_args()

    reglages = Reglages()
    recherche = RecherchePgvector(
        create_engine(reglages.database_url), EncodeurE5(reglages.modele_embedding)
    )
    for question in args.questions:
        print(f"\n❓ {question}   (seuil actuel : {reglages.seuil_confiance})")
        for rang, p in enumerate(recherche.chercher(question, args.projet, "membre", args.k), 1):
            extrait = " ".join(p.texte.split())[:110]
            print(f"  {rang}. {p.score:.3f}  [{p.categorie:<8}] {reference(p)}")
            print(f"            {extrait}…")


if __name__ == "__main__":
    main()
