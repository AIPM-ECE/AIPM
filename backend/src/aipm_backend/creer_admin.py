"""Crée le premier compte admin pédagogique (ou rend admin un compte existant).

    uv run python -m aipm_backend.creer_admin --email prenom.nom@ece.fr --nom "Prénom Nom"

Le mot de passe est demandé au clavier, sans écho : il n'apparaît ni dans l'historique du
terminal ni dans un fichier.
"""

import argparse
import getpass
import re
import sys

from sqlalchemy import create_engine

from aipm_agents.config import Reglages
from aipm_backend.auth import EMAIL
from aipm_backend.comptes import DepotComptesSQL
from aipm_backend.securite import hacher


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--email", required=True)
    parser.add_argument("--nom", required=True)
    args = parser.parse_args()
    if not re.match(EMAIL, args.email):
        print("Adresse e-mail invalide", file=sys.stderr)
        return 1

    mot_de_passe = getpass.getpass("Mot de passe (10 caractères minimum) : ")
    if len(mot_de_passe) < 10 or mot_de_passe != getpass.getpass("Confirmez : "):
        print("Mot de passe trop court ou différent", file=sys.stderr)
        return 1

    comptes = DepotComptesSQL(create_engine(Reglages().database_url))
    existant = comptes.par_email(args.email)
    if existant:
        comptes.modifier(
            existant.id, {"role": "admin", "actif": True, "mot_de_passe": hacher(mot_de_passe)}
        )
        print(f"{args.email} est maintenant admin pédagogique")
    else:
        comptes.creer(args.nom, args.email, "admin", hacher(mot_de_passe))
        print(f"Compte admin créé pour {args.email}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
