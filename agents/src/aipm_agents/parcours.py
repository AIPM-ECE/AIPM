"""Parcours d'un projet PBP, étape par étape, d'après les consignes de Boostcamp.

Sert à l'espace « Mon projet » : pour chaque étape, ce que l'équipe doit rendre, avec quel
modèle, selon quelle règle et pour quand. Contenu fixe, tiré de la source S10 (consignes des
rendus PBP) et des modèles indexés : rien n'est demandé au modèle de langage.
Les critères de qualité restent à compléter à partir des modules du cours (`a_completer`).
"""

from datetime import datetime

from pydantic import BaseModel

REGLE_DEPOT = (
    "Un seul dépôt par groupe sur Boostcamp, au format PDF, "
    "nommé M1PBP26_<GroupID>_<DocumentName>_<Version> (ex. M1PBP26_G1.7_ProjectVision_v1.0)."
)


class Etape(BaseModel):
    id: str
    numero: int
    titre: str
    objectif: str
    livrable: str | None = None  # nom du rendu Boostcamp
    echeance: datetime | None = None  # heure de Paris, telle qu'affichée sur Boostcamp
    modeles: list[str] = []  # titres des modèles indexés (catégorie « modele »)
    criteres: list[str] = []
    sources: list[str] = []
    a_completer: bool = False


ETAPES: list[Etape] = [
    Etape(
        id="comprendre",
        numero=0,
        titre="Comprendre le sujet",
        objectif=(
            "Lire le sujet du sponsor, reformuler le besoin avec ses mots et choisir "
            "l'approche de gestion de projet (prédictive, agile ou hybride)."
        ),
        modeles=["Modèle PBP : Collaborative Methodology Worksheet"],
        sources=["PMF Module 1 : Project Context"],
        a_completer=True,
    ),
    Etape(
        id="vision",
        numero=1,
        titre="Vision du projet",
        objectif="Dire pourquoi le projet existe : sa vision ou son objectif.",
        livrable="Assignment 1 : Project Vision",
        echeance=datetime(2026, 10, 25, 0, 0),
        modeles=["Modèle PBP : Project Vision Template"],
        criteres=[
            "Part de la note de projet du sponsor",
            "Donne les noms des membres de l'équipe",
            "Identifie le chef de projet",
            "Énonce le « pourquoi » comme vision ou objectif du projet",
        ],
        sources=["Consignes des rendus PBP"],
    ),
    Etape(
        id="cadrage",
        numero=2,
        titre="Cadrage",
        objectif=(
            "Fixer les paramètres de départ du projet (charte) et l'esquisse technique "
            "de la solution."
        ),
        livrable="Assignment 2.1 : Project Charter et 2.2 : Technical Outline",
        echeance=datetime(2026, 11, 10, 0, 0),
        modeles=[
            "Modèle PBP : Project Charter table",
            "Modèle PBP : Project_Charter_Form_Instructions",
            "Modèle PBP : Scope_Statement_Template",
        ],
        sources=["Consignes des rendus PBP", "PMF Module 2 : Initiation"],
        a_completer=True,
    ),
    Etape(
        id="specification",
        numero=3,
        titre="Spécification",
        objectif="Décrire complètement ce que la solution doit faire (spécification technique).",
        livrable="Assignment 3 : Specification",
        modeles=["Modèle PBP : Use_Case_Template", "Modèle PBP : Use Case Worksheet"],
        sources=[
            "Consignes des rendus PBP",
            "PMF Module 3 : Requirements, Stakeholders & Communication",
        ],
        a_completer=True,
    ),
    Etape(
        id="planification",
        numero=4,
        titre="Planification",
        objectif=(
            "Construire le plan de projet : WBS, planning, ressources et répartition des "
            "tâches, coûts, risques, communication."
        ),
        livrable="Assignment 4 : PBP Project Plan (draft)",
        echeance=datetime(2026, 11, 20, 23, 59),
        modeles=[
            "Modèle GPM1 : Project_Plan_Template",
            "Modèle PBP : RAM_Template",
            "Modèle GPM1 : Risk_Management_Plan_Template",
            "Modèle PBP : Communication_Plan_Template",
        ],
        sources=[
            "Consignes des rendus PBP",
            "PMF Module 3 : Requirements, Stakeholders & Communication",
            "PMF Module 4 : Resources & Costs",
            "PMF Module 5 : Risk, Communication, Quality",
        ],
        a_completer=True,
    ),
    Etape(
        id="suivi",
        numero=5,
        titre="Suivi et rapport de mi-parcours",
        objectif=(
            "Piloter le projet : réunions, rapport d'avancement (délai et budget), "
            "journal des changements et des problèmes."
        ),
        livrable="Assignment 4 : PBP Project Milestone 1 (rapport de mi-parcours)",
        echeance=datetime(2026, 12, 20, 23, 59),
        modeles=[
            "Modèle PBP : Meeting Agenda",
            "Modèle PBP : Status Report - Schedule and Budget",
            "Modèle PBP : Change Log",
            "Modèle PBP : Issue_Log_Template",
        ],
        sources=["Consignes des rendus PBP", "PMF Module 6 : Execution & Monitoring"],
        a_completer=True,
    ),
    Etape(
        id="livraison",
        numero=6,
        titre="Livraison et clôture",
        objectif="Livrer, clôturer le projet et tirer les leçons de l'expérience.",
        modeles=["Modèle PBP : Lessons_Learned_Checklist_Template"],
        sources=["PMF Module 7 : Change & Closing"],
        a_completer=True,
    ),
]


def etape(identifiant: str) -> Etape | None:
    return next((e for e in ETAPES if e.id == identifiant), None)
