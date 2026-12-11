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
    def enregistrer(self, projet_id: int, role: Role, question: str, reponse: Reponse) -> None: ...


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

    def enregistrer(self, projet_id: int, role: Role, question: str, reponse: Reponse) -> None:
        """Anonyme (décision RGPD du 09/12) : le rôle, jamais la personne."""
        with Session(self.moteur) as session, session.begin():
            session.add(
                m.Message(
                    projet_id=projet_id,
                    role=role,
                    question=question,
                    reponse=reponse.texte,
                    citations=[c.model_dump() for c in reponse.citations],
                    confiance=reponse.confiance,
                    refus=reponse.refus,
                )
            )


class DepotMemoire:
    """Pour les tests : mêmes méthodes, rien n'est écrit dans la base."""

    def __init__(self) -> None:
        self.projets: list[ProjetVu] = []
        self.messages: list[tuple[int, Role, str, Reponse]] = []

    def creer_projet(self, nom: str) -> ProjetVu:
        projet = ProjetVu(id=len(self.projets) + 1, nom=nom, phase="cadrage")
        self.projets.append(projet)
        return projet

    def lister_projets(self) -> list[ProjetVu]:
        return list(self.projets)

    def projet_existe(self, projet_id: int) -> bool:
        return any(p.id == projet_id for p in self.projets)

    def enregistrer(self, projet_id: int, role: Role, question: str, reponse: Reponse) -> None:
        self.messages.append((projet_id, role, question, reponse))
