"""Recherche RAG : interface commune aux implémentations (mémoire, pgvector)."""

from typing import Protocol

from aipm_agents.schemas import Passage, Role


class Recherche(Protocol):
    def chercher(self, question: str, projet_id: str, role: Role, k: int = 5) -> list[Passage]: ...


class RechercheVide:
    """En attendant l'index : aucun passage, donc l'agent refuse poliment."""

    def chercher(self, question: str, projet_id: str, role: Role, k: int = 5) -> list[Passage]:
        return []
