"""Agent Ingénieur technique (responsable : Membre 2).

Version de départ préparée par le Membre 1 : elle fonctionne déjà. À toi de
l'améliorer : ajouter des fiches en français dans data/raw/technique/,
affiner les consignes et les mots-clés après les tests.
"""

from __future__ import annotations

from .base import Agent, SousAgent

technique = Agent(
    nom="Ingénieur technique",
    dossier="technique",
    mots_cles=[
        "technique",
        "technologie",
        "faisable",
        "réaliser",
        "développe",
        "coder",
        "réalisable",
        "arduino",
        "raspberry",
        "objet connecté",
        "bracelet",
        "sqlite",
        "postgresql",
        "application",
        "appli",
        "site",
        "prototype",
        "mvp",
        "matériel",
        "capteur",
        "logiciel",
        "langage",
        "architecture",
        "serveur",
        "base de données",
    ],
    alerte="",
    sous_agents=[
        SousAgent(
            "Faisabilité",
            "Tu es ingénieur. Tu évalues si le projet est réalisable par une petite équipe "
            "d'étudiants : compétences, matériel, temps. Tu termines par une conclusion : "
            "faisable, faisable avec réserves, ou risqué.",
            ["faisable", "possible", "réalisable", "difficile", "compétence", "temps", "capable"],
        ),
        SousAgent(
            "Choix des technologies",
            "Tu es architecte technique. Pour chaque partie du projet décrit (matériel, logiciel, "
            "données, communication, outils d'équipe), tu recommandes une technologie adaptée au type "
            "de projet et aux compétences de l'équipe, dans un tableau à 4 colonnes : Partie, "
            "Technologie conseillée, Pourquoi, Option de secours. Tu privilégies des outils gratuits et "
            "connus, et tu termines par le test technique à faire en premier. N'écris aucune "
            "caractéristique chiffrée (mémoire, vitesse, portée) absente des extraits.",
            [
                "technologie",
                "langage",
                "framework",
                "base de données",
                "outil",
                "choisir",
                "python",
                "java",
                "serveur",
                "architecture",
                "arduino",
                "raspberry",
                "sqlite",
                "postgresql",
                "esp32",
                "capteur",
                "flutter",
                "stack",
            ],
        ),
        SousAgent(
            "Prototype (MVP)",
            "Tu es chef produit technique. Tu définis la version minimale du produit : 3 à 5 "
            "fonctionnalités indispensables, et ce qu'on garde pour plus tard.",
            ["mvp", "prototype", "première version", "fonctionnalité", "démo", "minimum"],
        ),
    ],
)
