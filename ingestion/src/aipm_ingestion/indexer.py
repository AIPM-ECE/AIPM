"""Indexation des sources : catalogue → lecture → découpage → vecteurs → base.

Lancer : uv run python -m aipm_ingestion.indexer
Relançable sans risque : une source dont le texte n'a pas changé est sautée.
"""

import argparse
import hashlib
from collections import Counter
from pathlib import Path

from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from aipm_agents.config import Reglages
from aipm_agents.db.modeles import Passage, Source
from aipm_agents.vecteurs import Encodeur, EncodeurE5
from aipm_ingestion.catalogue import Document, lister
from aipm_ingestion.decoupage import decouper
from aipm_ingestion.lecture import lire

# multilingual-e5-base lit 512 jetons au plus (environ 390 mots anglais) : au-delà, la fin est coupée
TAILLE = 300
CHEVAUCHEMENT = 40


def preparer(document: Document) -> tuple[str, list[tuple[str, int | None, str]]]:
    """Lit et découpe un document. Renvoie l'empreinte de son texte et ses passages
    (section, page, texte). L'empreinte porte sur le texte, pas sur le fichier :
    une reconversion LibreOffice ne change rien, deux modèles identiques sont repérés."""
    passages = [
        (bloc.section, bloc.page, morceau)
        for bloc in lire(document.chemin)
        for morceau in decouper(bloc.texte, TAILLE, CHEVAUCHEMENT)
    ]
    texte = "\n".join(morceau for _, _, morceau in passages)
    return hashlib.sha256(texte.encode()).hexdigest(), passages


def indexer_document(session: Session, document: Document, encodeur: Encodeur) -> str:
    """Indexe un document dans une transaction : tout ou rien. Renvoie ce qui a été fait."""
    empreinte, passages = preparer(document)
    if not passages:
        return "vide"

    with session.begin():
        ancienne = session.scalar(
            select(Source).where(Source.titre == document.titre, Source.projet_id.is_(None))
        )
        if ancienne is not None and ancienne.empreinte == empreinte:
            return "inchangé"
        if session.scalar(select(Source.id).where(Source.empreinte == empreinte)):
            return "doublon"  # même texte déjà indexé sous un autre titre

        if ancienne is not None:
            session.delete(ancienne)  # ses passages partent avec elle (cascade)
            session.flush()

        vecteurs = encodeur.encoder_passages([texte for _, _, texte in passages])
        session.add(
            Source(
                titre=document.titre,
                type=document.chemin.suffix.lstrip(".").lower(),
                etiquette=document.etiquette,
                empreinte=empreinte,
                passages=[
                    Passage(section=section[:300], page=page, texte=texte, embedding=vecteur)
                    for (section, page, texte), vecteur in zip(passages, vecteurs, strict=True)
                ],
            )
        )
        return "remplacé" if ancienne is not None else "ajouté"


def main() -> None:
    parser = argparse.ArgumentParser(description="Indexe les sources validées dans la base.")
    parser.add_argument("--dossier", type=Path, default=Path("data/sources"))
    parser.add_argument("--catalogue", type=Path, default=Path("ingestion/catalogue.toml"))
    args = parser.parse_args()

    documents, oublies = lister(args.catalogue, args.dossier)
    for chemin in oublies:
        print(f"⚠ absent du catalogue, ignoré : {chemin}")

    reglages = Reglages()
    encodeur = EncodeurE5(reglages.modele_embedding)
    bilan: Counter[str] = Counter()
    with Session(create_engine(reglages.database_url)) as session:
        for numero, document in enumerate(documents, start=1):
            resultat = indexer_document(session, document, encodeur)
            bilan[resultat] += 1
            print(f"[{numero:>2}/{len(documents)}] {resultat:<9} {document.ref} {document.titre}")

    print("Bilan :", ", ".join(f"{n} {etat}" for etat, n in bilan.most_common()))


if __name__ == "__main__":
    main()
