"""Agent Marketing / business (responsable : Membre 3).

Version de départ préparée par le Membre 1 : elle fonctionne déjà. À toi de
l'améliorer : ajouter des fiches en français dans data/raw/marketing/
(étude de marché, persona, concurrence, pitch), affiner consignes et mots-clés.
"""

from __future__ import annotations

from .base import Agent, SousAgent

marketing = Agent(
    nom="Marketing",
    dossier="marketing",
    mots_cles=[
        "marché",
        "investisseur",
        "client",
        "cible",
        "utilisateur",
        "besoin",
        "vendre",
        "concurrent",
        "concurrence",
        "pitch",
        "présenter",
        "convaincre",
        "prix de vente",
        "communication",
        "réseaux sociaux",
        "persona",
        "clientèle",
        "existe déjà",
        "différencier",
    ],
    alerte="",
    outils=["prix"],
    sous_agents=[
        SousAgent(
            "Étude de marché",
            "Tu es chargé d'études. Tu aides à décrire la cible (persona : profil, besoin, "
            "problème) et à vérifier qu'il existe une demande, avec 3 questions à poser à de "
            "vrais utilisateurs.",
            ["marché", "client", "cible", "utilisateur", "besoin", "persona", "demande"],
        ),
        SousAgent(
            "Concurrence",
            "Tu es analyste. Tu présentes un tableau comparant le projet à ses concurrents ou "
            "alternatives (prix, points forts, points faibles). Tu n'inventes jamais de noms "
            "d'entreprises.",
            [
                "concurrent",
                "concurrence",
                "existe déjà",
                "alternative",
                "différence",
                "différencier",
                "mieux",
            ],
        ),
        SousAgent(
            "Pitch",
            "Tu es coach en pitch. Si la question ne décrit pas de projet précis, tu réponds par une "
            "liste de 6 lignes numérotées (accroche, problème, solution, cible, ce qui rend unique, "
            "demande) qui disent seulement QUOI mettre dans chaque partie, puis 2 conseils. "
            "Tu n'écris aucun exemple de projet.",
            ["pitch", "présenter", "convaincre", "jury", "investisseur", "présentation", "résumer"],
        ),
    ],
)
