"""Lecture des sources : du fichier au texte, avec la section et la page pour les citations.

Chaque format a sa fonction ; `lire` choisit la bonne d'après l'extension.
"""

import re
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

import pymupdf
from docx import Document as DocumentWord
from docx.table import Table
from openpyxl import load_workbook

# Lignes sans contenu en tête des diapositives : date (10/11/2026), numéro de page ou de slide
BRUIT = re.compile(r"[\d\s/.:-]+")


@dataclass
class Bloc:
    """Un morceau de texte d'une même section (et d'une même page pour un PDF)."""

    texte: str
    section: str = ""
    page: int | None = None


def nettoyer(texte: str) -> str:
    """Retire les espaces en trop et les lignes vides."""
    lignes = (" ".join(ligne.split()) for ligne in texte.splitlines())
    return "\n".join(ligne for ligne in lignes if ligne)


def lire_pdf(chemin: Path) -> list[Bloc]:
    """Une page = un bloc. Les supports de cours sont des diapositives : la première
    ligne courte de la page sert de titre de section."""
    blocs = []
    with pymupdf.open(chemin) as pdf:
        for numero, page in enumerate(pdf, start=1):
            lignes = [
                ligne
                for ligne in nettoyer(page.get_text()).splitlines()
                if not BRUIT.fullmatch(ligne)
            ]
            if not lignes:
                continue
            section = lignes[0] if len(lignes[0]) <= 80 else ""
            blocs.append(Bloc("\n".join(lignes), section, numero))
    return blocs


def _tableau_en_texte(tableau: Table) -> str:
    """Une ligne de tableau = « cellule | cellule | … », sans répéter les cellules fusionnées."""
    lignes = []
    for rangee in tableau.rows:
        cellules: list[str] = []
        for cellule in rangee.cells:
            texte = " ".join(cellule.text.split())
            if texte and (not cellules or cellules[-1] != texte):
                cellules.append(texte)
        if cellules:
            lignes.append(" | ".join(cellules))
    return "\n".join(lignes)


def lire_docx(chemin: Path) -> list[Bloc]:
    """Parcourt paragraphes et tableaux dans l'ordre ; un titre Word ouvre une nouvelle section."""
    blocs = []
    section, morceaux = "", []

    def fermer() -> None:
        texte = nettoyer("\n".join(morceaux))
        if texte:
            blocs.append(Bloc(texte, section))
        elif section:  # titre sans contenu (formulaire) : on le garde, c'est une rubrique
            blocs.append(Bloc(section, section))

    for element in DocumentWord(chemin).iter_inner_content():
        if isinstance(element, Table):
            morceaux.append(_tableau_en_texte(element))
            continue
        style = element.style.name if element.style is not None else ""
        if style.startswith(("Heading", "Titre", "Title", "Level")) and element.text.strip():
            fermer()
            section, morceaux = " ".join(element.text.split()), []
        else:
            morceaux.append(element.text)
    fermer()
    return blocs


def lire_xlsx(chemin: Path) -> list[Bloc]:
    """Une feuille = un bloc, la feuille donne la section ; une ligne = « cellule | cellule »."""
    blocs = []
    classeur = load_workbook(chemin, read_only=True, data_only=True)
    try:
        for feuille in classeur.worksheets:
            lignes = []
            for rangee in feuille.iter_rows(values_only=True):
                cellules = [str(v).strip() for v in rangee if v is not None and str(v).strip()]
                # une ligne faite seulement de nombres (numéros de lignes vides, dates
                # stockées en nombre) n'a pas de sens pour le modèle
                if cellules and not all(BRUIT.fullmatch(c) for c in cellules):
                    lignes.append(" | ".join(cellules))
            texte = nettoyer("\n".join(lignes))
            if texte:
                blocs.append(Bloc(texte, feuille.title))
    finally:
        classeur.close()
    return blocs


def lire_txt(chemin: Path) -> list[Bloc]:
    """Un titre Markdown (« ### Assignment 2.1: Project Charter ») ouvre une nouvelle section :
    chaque devoir des consignes devient son propre bloc, au lieu d'un seul gros texte."""
    blocs, section, lignes = [], "", []
    for ligne in chemin.read_text(encoding="utf-8", errors="replace").splitlines() + ["#"]:
        if ligne.startswith("#"):
            texte = nettoyer("\n".join(lignes))
            if texte:
                blocs.append(Bloc(texte, section))
            section, lignes = ligne.lstrip("#").strip(), []
        else:
            lignes.append(ligne)
    return blocs


def retirer_repetitions(blocs: list[Bloc], seuil: int = 3, part: float = 0.6) -> list[Bloc]:
    """Retire les lignes présentes dans au moins `seuil` blocs ET au moins `part` des blocs
    d'un même document : en-têtes répétés sur chaque feuille Excel (« Project | Project
    title here | … »), pieds de page des diapositives. Ce bruit rend les chunks proches de
    n'importe quelle question. La double condition protège une information répétée dans
    quelques sections seulement (la convention de nommage, dans 3 devoirs sur 6).
    Les blocs devenus vides disparaissent."""
    presences = Counter(ligne for b in blocs for ligne in set(b.texte.splitlines()))
    limite = max(seuil, part * len(blocs))
    nettoyes = []
    for b in blocs:
        lignes = [ligne for ligne in b.texte.splitlines() if presences[ligne] < limite]
        if lignes:
            nettoyes.append(Bloc("\n".join(lignes), b.section, b.page))
    return nettoyes


LECTEURS = {".pdf": lire_pdf, ".docx": lire_docx, ".xlsx": lire_xlsx, ".txt": lire_txt}


def lire(chemin: Path) -> list[Bloc]:
    try:
        lecteur = LECTEURS[chemin.suffix.lower()]
    except KeyError:
        raise ValueError(f"Format non pris en charge : {chemin.name}") from None
    return lecteur(chemin)
