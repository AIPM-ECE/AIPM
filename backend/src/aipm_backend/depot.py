"""Accès aux projets et aux messages, derrière une interface commune : la base
PostgreSQL en vrai, une version en mémoire pour les tests de l'API."""

from typing import Protocol

from pydantic import BaseModel
from sqlalchemy import Engine, select
from sqlalchemy.orm import Session

from aipm_agents.db import modeles as m
from aipm_agents.schemas import Reponse, Role


class ProjetVu(BaseModel):
    id: int
    nom: str
    phase: str


class Depot(Protocol):
    def creer_projet(self, nom: str) -> ProjetVu: ...
    def lister_projets(self) -> list[ProjetVu]: ...
    def projet_existe(self, projet_id: int) -> bool: ...
    def enregistrer(self, projet_id: int, role: Role, question: str, reponse: Reponse) -> int: ...
    def enregistrer_retour(self, message_id: int, pouce: int, commentaire: str | None) -> bool: ...


class DepotSQL:
    def __init__(self, moteur: Engine) -> None:
        self.moteur = moteur

    def creer_projet(self, nom: str) -> ProjetVu:
        with Session(self.moteur) as session, session.begin():
            projet = m.Projet(nom=nom, phase="cadrage")
            session.add(projet)
            session.flush()
            return ProjetVu(id=projet.id, nom=projet.nom, phase=projet.phase)

    def lister_projets(self) -> list[ProjetVu]:
        with Session(self.moteur) as session:
            projets = session.scalars(select(m.Projet).order_by(m.Projet.id))
            return [ProjetVu(id=p.id, nom=p.nom, phase=p.phase) for p in projets]

    def projet_existe(self, projet_id: int) -> bool:
        with Session(self.moteur) as session:
            return session.get(m.Projet, projet_id) is not None

    def enregistrer(self, projet_id: int, role: Role, question: str, reponse: Reponse) -> int:
        """Anonyme (décision RGPD du 09/12) : le rôle, jamais la personne."""
        with Session(self.moteur) as session, session.begin():
            message = m.Message(
                projet_id=projet_id,
                role=role,
                question=question,
                reponse=reponse.texte,
                citations=[c.model_dump() for c in reponse.citations],
                confiance=reponse.confiance,
                refus=reponse.refus,
            )
            session.add(message)
            session.flush()
            return message.id

    def enregistrer_retour(self, message_id: int, pouce: int, commentaire: str | None) -> bool:
        """Avis anonyme sur une réponse. False si le message n'existe pas."""
        with Session(self.moteur) as session, session.begin():
            if session.get(m.Message, message_id) is None:
                return False
            session.add(m.Retour(message_id=message_id, pouce=pouce, commentaire=commentaire))
            return True


class DepotMemoire:
    """Pour les tests : mêmes méthodes, rien n'est écrit dans la base."""

    def __init__(self) -> None:
        self.projets: list[ProjetVu] = []
        self.messages: list[tuple[int, Role, str, Reponse]] = []
        self.retours: list[tuple[int, int, str | None]] = []

    def creer_projet(self, nom: str) -> ProjetVu:
        projet = ProjetVu(id=len(self.projets) + 1, nom=nom, phase="cadrage")
        self.projets.append(projet)
        return projet

    def lister_projets(self) -> list[ProjetVu]:
        return list(self.projets)

    def projet_existe(self, projet_id: int) -> bool:
        return any(p.id == projet_id for p in self.projets)

    def enregistrer(self, projet_id: int, role: Role, question: str, reponse: Reponse) -> int:
        self.messages.append((projet_id, role, question, reponse))
        return len(self.messages)

    def enregistrer_retour(self, message_id: int, pouce: int, commentaire: str | None) -> bool:
        if not 1 <= message_id <= len(self.messages):
            return False
        self.retours.append((message_id, pouce, commentaire))
        return True
