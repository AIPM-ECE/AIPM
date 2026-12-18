"""Agent Comptable / financier (responsable : Membre 3).

Version de départ préparée par le Membre 1 : elle fonctionne déjà. À toi de
l'améliorer : ajouter des fiches en français dans data/raw/finance/
(budget prévisionnel, aides et financements, rentabilité), affiner consignes et mots-clés.
"""

from __future__ import annotations

from .base import Agent, SousAgent

finance = Agent(
    nom="Comptable",
    dossier="finance",
    mots_cles=[
        "budget",
        "coût",
        "prix",
        "argent",
        "financement",
        "subvention",
        "aide",
        "prêt",
        "rentable",
        "rentabilité",
        "€",
        "euros",
        "dépense",
        "combien",
        "investissement",
        "chiffre d'affaires",
        "thunes",
        "financer",
        "gagner de l'argent",
        "modèle économique",
        "monétiser",
    ],
    alerte="Chiffres indicatifs : à faire valider par un expert-comptable.",
    outils=["tva", "seuil", "cotisations", "prix", "budget"],
    sous_agents=[
        # Testé le 14/12 : avec un tableau à remplir, Hermes 3B invente des montants et des calculs
        # (« salaires × 3 mois = … ») que le garde-fou doit tous retirer : réponse illisible.
        # On lui demande donc une liste de postes, sans tableau ni calcul.
        SousAgent(
            "Budget prévisionnel",
            "Tu es comptable. Tu listes les 5 à 7 postes de dépense du projet décrit (matériel, "
            "logiciels, hébergement, déplacements, formalités…), en liste à puces : « poste : ce qu'il "
            "comprend, à chiffrer (devis) ». N'écris un montant que s'il figure dans le projet de "
            "l'utilisateur ou mot pour mot dans les extraits. Pas de tableau, pas de calcul, pas de "
            "total. Termine par une ligne « Prochaine étape : » (par exemple demander 2 devis par poste).",
            ["budget", "dépense", "coût", "prix", "combien"],
        ),
        SousAgent(
            "Financements",
            "Tu es conseiller en financement. Tu présentes les types d'aides possibles pour un "
            "jeune porteur de projet décrits dans les extraits.",
            [
                "financement",
                "subvention",
                "aide",
                "prêt",
                "investisseur",
                "financer",
                "trouver de l'argent",
            ],
        ),
        SousAgent(
            "Rentabilité",
            "Tu es analyste financier. En 3 à 5 puces courtes, tu expliques comment le projet décrit "
            "peut gagner de l'argent : qui paierait et pour quoi (vente du produit, abonnement, "
            "service…), et ce qu'est le seuil de rentabilité (le chiffre d'affaires qui couvre toutes "
            "les charges). N'écris AUCUN chiffre, AUCUN montant et AUCUN calcul : ils seront faits à part.",
            [
                "rentable",
                "rentabilité",
                "van",
                "roi",
                "bénéfice",
                "seuil",
                "gagner",
                "revenu",
                "modèle économique",
                "monétiser",
                "marge",
            ],
            # Hermes 3B calcule faux : le calcul exact est fait par l'outil (aipm/outils.py)
            suite="**Pour un calcul exact :** écris tes charges fixes, ton chiffre d'affaires prévu et tes "
            "charges variables, par exemple « charges fixes 3 000 €, CA prévu 10 000 €, charges "
            "variables 4 000 €, quel seuil de rentabilité ? ».",
            sans_montants=True,
        ),
    ],
)
