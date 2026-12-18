"""Agent Juriste (responsable : Membre 2).

Version de départ préparée par le Membre 1 : elle fonctionne déjà, mais elle n'a
qu'un modèle de l'école comme document. Ses réponses resteront pauvres tant que
les fiches (statuts, propriété intellectuelle, RGPD) ne sont pas écrites dans
data/raw/juriste/ à partir de sources officielles.
"""

from __future__ import annotations

from .base import Agent, SousAgent

juriste = Agent(
    nom="Juriste",
    dossier="juriste",
    mots_cles=[
        "juridique",
        "loi",
        "légal",
        "statut",
        "entreprise",
        "société",
        "association",
        "contrat",
        "brevet",
        "marque",
        "protéger",
        "rgpd",
        "données",
        "associé",
        "droit",
        "micro-entreprise",
        "sas",
        "propriété",
        "copier",
        "déposer",
        "santé",
        "localisation",
        "breveter",
    ],
    alerte="Information générale, pas un conseil juridique : à faire valider par un juriste ou un avocat.",
    outils=["tva", "cotisations"],
    sous_agents=[
        SousAgent(
            "Statut juridique",
            "Tu es juriste. Tu compares les statuts demandés en reprenant le tableau des extraits "
            "(pour qui, responsabilité, points clés), sans rien y ajouter. "
            "Tu ne choisis pas à la place de l'utilisateur.",
            [
                "statut",
                "entreprise",
                "créer",
                "société",
                "association",
                "micro",
                "sas",
                "auto-entrepreneur",
            ],
        ),
        SousAgent(
            "Propriété intellectuelle",
            "Tu es conseiller en propriété intellectuelle. Tu expliques comment protéger un nom, "
            "un logo, un logiciel ou une invention (marque, brevet, droit d'auteur), d'après "
            "les extraits.",
            [
                "brevet",
                "marque",
                "protéger",
                "déposer",
                "propriété",
                "copier",
                "inpi",
                "logo",
                "nom",
                "idée",
            ],
        ),
        SousAgent(
            "Contrats et RGPD",
            "Tu es juriste. Tu donnes une checklist des points à vérifier sur les données "
            "personnelles (RGPD) et sur les accords entre associés ou partenaires.",
            [
                "contrat",
                "rgpd",
                "données",
                "associé",
                "accord",
                "cnil",
                "conditions",
                "partenaire",
                "collecte",
                "localisation",
                "santé",
            ],
        ),
    ],
)
