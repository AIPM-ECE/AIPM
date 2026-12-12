"""Point d'entrée de l'API. Lancer : uv run uvicorn aipm_backend.main:app --reload"""

from contextlib import asynccontextmanager
from functools import lru_cache
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, Path
from pydantic import BaseModel, Field
from sqlalchemy import Engine, create_engine

from aipm_agents.config import Reglages
from aipm_agents.llm import ClientCompatibleOpenAI, ModeleDemo, ModeleLangage
from aipm_agents.recherche import Recherche, RecherchePgvector
from aipm_agents.reponse import repondre
from aipm_agents.schemas import Reponse, Role
from aipm_agents.vecteurs import EncodeurE5
from aipm_backend.auth import Comptes, admin, connexion, public, tuteur, utilisateur_optionnel
from aipm_backend.comptes import CompteVu
from aipm_backend.depot import Depot, DepotSQL, ProjetVu
from aipm_backend.securite import reglages_auth

# PostgreSQL refuse le caractère nul et les entiers de plus de 32 bits : sans ces contrôles,
# l'API répondrait 500 au lieu de 422.
ProjetId = Annotated[int, Path(ge=1, le=2_147_483_647)]


class Question(BaseModel):
    question: str = Field(min_length=1, max_length=2000, pattern=r"^[^\x00]+$")
    role: Role = "membre"


class NouveauProjet(BaseModel):
    # Ni balise HTML ni caractère de contrôle : le nom est réaffiché tel quel par les interfaces
    nom: str = Field(min_length=1, max_length=200, pattern=r"^[^<>\x00-\x1f]+$")


# Ressources lourdes créées une seule fois (lru_cache) : le modèle e5 pèse 1,1 Go
# en mémoire et met plusieurs secondes à charger.
@lru_cache
def reglages() -> Reglages:
    return Reglages()


@lru_cache
def moteur() -> Engine:
    return create_engine(reglages().database_url)


@lru_cache
def encodeur() -> EncodeurE5:
    return EncodeurE5(reglages().modele_embedding)


def modele_langage() -> ModeleLangage:
    if reglages().llm_api_key:
        return ClientCompatibleOpenAI(reglages())
    return ModeleDemo()


def recherche() -> Recherche:
    return RecherchePgvector(moteur(), encodeur())


def depot() -> Depot:
    return DepotSQL(moteur())


@asynccontextmanager
async def demarrage(app: FastAPI):
    # Charge le modèle e5 avant la première question, pas pendant
    encodeur().encoder_question("préchauffage")
    yield


app = FastAPI(
    title="AIPM",
    version="0.1.0",
    description="Contrat : docs/CONTRAT_API.md",
    lifespan=demarrage,
)


app.include_router(connexion)
app.include_router(admin)
app.include_router(tuteur)
app.include_router(public)


@app.get("/health")
def sante() -> dict[str, str]:
    return {"statut": "ok"}


@app.post("/projects", status_code=201)
def creer_projet(corps: NouveauProjet, base: Annotated[Depot, Depends(depot)]) -> ProjetVu:
    return base.creer_projet(corps.nom)


@app.get("/projects")
def lister_projets(base: Annotated[Depot, Depends(depot)]) -> list[ProjetVu]:
    return base.lister_projets()


@app.post("/projects/{projet_id}/ask")
def demander(
    projet_id: ProjetId,
    corps: Question,
    llm: Annotated[ModeleLangage, Depends(modele_langage)],
    rag: Annotated[Recherche, Depends(recherche)],
    base: Annotated[Depot, Depends(depot)],
    comptes: Comptes,
    compte: Annotated[CompteVu | None, Depends(utilisateur_optionnel)],
) -> Reponse:
    if compte is None and reglages_auth().auth_obligatoire:
        raise HTTPException(status_code=401, detail="Connexion requise")
    plateforme = comptes.plateforme()
    if plateforme.maintenance and (compte is None or compte.role != "admin"):
        raise HTTPException(status_code=503, detail="AIPM est en maintenance")
    if not base.projet_existe(projet_id):
        raise HTTPException(status_code=404, detail=f"Projet {projet_id} inconnu")
    # Connecté : le rôle vient du jeton, jamais du corps (on ne peut pas se dire admin)
    role = compte.role if compte else corps.role
    seuil = plateforme.seuil_confiance or reglages().seuil_confiance
    passages = rag.chercher(corps.question, str(projet_id), role)
    reponse = repondre(corps.question, role, passages, llm, seuil)
    base.enregistrer(projet_id, role, corps.question, reponse)
    return reponse
