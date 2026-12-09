"""Point d'entrée de l'API. Lancer : uv run uvicorn aipm_backend.main:app --reload"""

from functools import lru_cache
from typing import Annotated

from fastapi import Depends, FastAPI
from pydantic import BaseModel, Field

from aipm_agents.config import Reglages
from aipm_agents.llm import ClientCompatibleOpenAI, ModeleLangage
from aipm_agents.recherche import Recherche, RechercheVide
from aipm_agents.reponse import repondre
from aipm_agents.schemas import Reponse, Role

app = FastAPI(title="AIPM", version="0.1.0", description="Contrat : docs/CONTRAT_API.md")


class Question(BaseModel):
    question: str = Field(min_length=1, max_length=2000)
    role: Role = "membre"


@lru_cache
def reglages() -> Reglages:
    return Reglages()


def modele_langage() -> ModeleLangage:
    return ClientCompatibleOpenAI(reglages())


def recherche() -> Recherche:
    # Remplacé par la recherche pgvector quand l'index sera prêt.
    return RechercheVide()


@app.get("/health")
def sante() -> dict[str, str]:
    return {"statut": "ok"}


@app.post("/projects/{projet_id}/ask")
def demander(
    projet_id: str,
    corps: Question,
    llm: Annotated[ModeleLangage, Depends(modele_langage)],
    rag: Annotated[Recherche, Depends(recherche)],
) -> Reponse:
    passages = rag.chercher(corps.question, projet_id, corps.role)
    return repondre(corps.question, corps.role, passages, llm, reglages().seuil_confiance)
