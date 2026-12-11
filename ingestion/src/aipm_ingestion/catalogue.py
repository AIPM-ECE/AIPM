"""Lecture du catalogue : quels fichiers ingérer, avec quel titre et quelle étiquette."""

import tomllib
from dataclasses import dataclass
from pathlib import Path

FORMATS = {".pdf", ".docx", ".xlsx", ".txt"}


@dataclass(frozen=True)
class Document:
    ref: str  # S01, S02…
    titre: str  # titre cité dans les réponses
    chemin: Path
    etiquette: str  # « Règle ECE » ou « Bonne pratique générale »
    categorie: str = "cours"  # cours, consigne ou modele


def lister(catalogue: Path, dossier: Path) -> tuple[list[Document], list[Path]]:
    """Renvoie les documents à ingérer et les fichiers lisibles qu'aucune entrée ne désigne."""
    entrees = tomllib.loads(catalogue.read_text(encoding="utf-8"))["source"]
    documents: list[Document] = []
    deja_pris: set[Path] = set()

    for entree in entrees:
        trouves = sorted(
            {
                f
                for motif in entree["fichiers"]
                for f in dossier.glob(motif)
                if f.suffix.lower() in FORMATS and f not in deja_pris
            }
        )
        for f in trouves:
            titre = entree["titre"] if len(trouves) == 1 else f"{entree['titre']} : {f.stem}"
            documents.append(
                Document(entree["ref"], titre, f, entree["etiquette"], entree["categorie"])
            )
            deja_pris.add(f)

    oublies = sorted(
        f
        for f in dossier.rglob("*")
        if f.is_file() and f.suffix.lower() in FORMATS and f not in deja_pris
    )
    return documents, oublies
