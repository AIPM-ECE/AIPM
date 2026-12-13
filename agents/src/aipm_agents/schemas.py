"""Objets échangés entre la recherche, le modèle de réponse et l'API."""

from typing import Literal

from pydantic import BaseModel, Field

Role = Literal["membre", "chef_de_projet", "tuteur", "admin"]
Etiquette = Literal["Règle ECE", "Bonne pratique générale"]
Categorie = Literal["cours", "consigne", "modele"]


class Passage(BaseModel):
    """Un extrait de source validée, renvoyé par la recherche RAG."""

    document: str
    section: str
    texte: str
    score: float = Field(ge=0, le=1, description="Similarité avec la question")
    etiquette: Etiquette = "Bonne pratique générale"
    page: int | None = None
    categorie: Categorie = "cours"


class Citation(BaseModel):
    numero: int
    document: str
    section: str
    page: int | None = None
    extrait: str = ""  # le passage cité, pour l'afficher à côté de la réponse


class Reponse(BaseModel):
    texte: str
    citations: list[Citation]
    confiance: float
    etiquette: Etiquette | None
    refus: bool = False
