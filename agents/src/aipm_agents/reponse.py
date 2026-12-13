"""Modèle de réponse : seuil de confiance, consigne, appel au LLM, citations."""

import logging
import re

from openai import APIError

from aipm_agents.consignes import HORS_SOURCES, SYSTEME, message_utilisateur
from aipm_agents.llm import ModeleLangage
from aipm_agents.schemas import Citation, Passage, Reponse, Role

journal = logging.getLogger(__name__)

MESSAGE_REFUS = (
    "Je ne trouve pas de réponse fiable dans les sources validées. "
    "Pose la question à ton tuteur, il pourra t'aider."
)
MESSAGE_INDISPONIBLE = (
    "AIPM n'a pas pu rédiger de réponse pour le moment (modèle occupé ou indisponible). "
    "Réessaie dans un instant ; si le problème continue, préviens ton tuteur."
)
NUMERO = re.compile(r"\[(\d+)\]")


def reference(p: Passage) -> str:
    """« PMF Module 5 : Risk, Communication, Quality, Risk identification, p. 5 »"""
    morceaux = [p.document, p.section, f"p. {p.page}" if p.page else ""]
    return ", ".join(m for m in morceaux if m)


def citations_utilisees(texte: str, passages: list[Passage]) -> tuple[str, list[Passage]]:
    """Garde seulement les passages cités dans le texte, renumérotés dans l'ordre d'apparition :
    « … [3] … [1] » devient « … [1] … [2] ». Un numéro qui ne correspond à aucun passage
    est retiré du texte. Sans aucun numéro, tous les passages restent listés (sources
    consultées) : mieux vaut trop de sources qu'aucune."""
    ordre: list[int] = []
    for n in NUMERO.findall(texte):
        i = int(n)
        if 1 <= i <= len(passages) and i not in ordre:
            ordre.append(i)
    if not ordre:
        return NUMERO.sub("", texte).strip(), passages
    nouveau = {ancien: rang for rang, ancien in enumerate(ordre, start=1)}

    def renumeroter(m: re.Match[str]) -> str:
        i = int(m.group(1))
        return f"[{nouveau[i]}]" if i in nouveau else ""

    return NUMERO.sub(renumeroter, texte).strip(), [passages[i - 1] for i in ordre]


def repondre(
    question: str,
    role: Role,
    passages: list[Passage],
    llm: ModeleLangage,
    seuil: float,
) -> Reponse:
    confiance = max((p.score for p in passages), default=0.0)
    refus = Reponse(
        texte=MESSAGE_REFUS, citations=[], confiance=confiance, etiquette=None, refus=True
    )
    if confiance < seuil:
        return refus

    # Le seuil décide seulement de répondre ou de refuser. Il ne trie pas les passages :
    # les scores e5 des en-têtes de tableau sont gonflés (0,80) et ceux d'un vrai passage
    # de cours parfois plus bas (0,77, mesuré le 10/12 sur le SPI) ; le classement de la
    # recherche est plus fiable que le score brut.
    numerotes = "\n\n".join(
        f"[{i}] {reference(p)}\n{p.texte}" for i, p in enumerate(passages, start=1)
    )
    try:
        texte = llm.generer(SYSTEME, message_utilisateur(question, role, numerotes))
    # Délai dépassé, serveur occupé ou en panne (APIError couvre les trois côté OpenAI) :
    # un message clair plutôt qu'une erreur 500
    except (APIError, TimeoutError):
        journal.exception("Le modèle de langage n'a pas répondu")
        return refus.model_copy(update={"texte": MESSAGE_INDISPONIBLE})

    # Second filet après le seuil : le modèle dit lui-même que les passages ne répondent pas
    if HORS_SOURCES in texte:
        return refus

    texte, cites = citations_utilisees(texte, passages)
    etiquette = (
        "Règle ECE" if any(p.etiquette == "Règle ECE" for p in cites) else "Bonne pratique générale"
    )
    citations = [
        Citation(
            numero=i, document=p.document, section=p.section, page=p.page, extrait=p.texte[:400]
        )
        for i, p in enumerate(cites, start=1)
    ]
    return Reponse(texte=texte, citations=citations, confiance=confiance, etiquette=etiquette)
