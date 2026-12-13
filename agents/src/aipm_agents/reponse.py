"""Modèle de réponse : seuil de confiance, consigne, appel au LLM, citations."""

from aipm_agents.consignes import SYSTEME, message_utilisateur
from aipm_agents.llm import ModeleLangage
from aipm_agents.schemas import Citation, Passage, Reponse, Role

MESSAGE_REFUS = (
    "Je ne trouve pas de réponse fiable dans les sources validées. "
    "Pose la question à ton tuteur, il pourra t'aider."
)


def reference(p: Passage) -> str:
    """« PMF Module 5 : Risk, Communication, Quality, Risk identification, p. 5 »"""
    morceaux = [p.document, p.section, f"p. {p.page}" if p.page else ""]
    return ", ".join(m for m in morceaux if m)


def repondre(
    question: str,
    role: Role,
    passages: list[Passage],
    llm: ModeleLangage,
    seuil: float,
) -> Reponse:
    confiance = max((p.score for p in passages), default=0.0)
    if confiance < seuil:
        return Reponse(
            texte=MESSAGE_REFUS, citations=[], confiance=confiance, etiquette=None, refus=True
        )

    # Le seuil décide seulement de répondre ou de refuser. Il ne trie pas les passages :
    # les scores e5 des en-têtes de tableau sont gonflés (0,80) et ceux d'un vrai passage
    # de cours parfois plus bas (0,77, mesuré le 10/12 sur le SPI) ; le classement de la
    # recherche est plus fiable que le score brut.
    retenus = passages
    numerotes = "\n\n".join(
        f"[{i}] {reference(p)}\n{p.texte}" for i, p in enumerate(retenus, start=1)
    )
    texte = llm.generer(SYSTEME, message_utilisateur(question, role, numerotes))

    etiquette = (
        "Règle ECE"
        if any(p.etiquette == "Règle ECE" for p in retenus)
        else "Bonne pratique générale"
    )
    citations = [
        Citation(
            numero=i, document=p.document, section=p.section, page=p.page, extrait=p.texte[:400]
        )
        for i, p in enumerate(retenus, start=1)
    ]
    return Reponse(texte=texte, citations=citations, confiance=confiance, etiquette=etiquette)
