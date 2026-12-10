"""Recherche RAG : interface commune aux implémentations (vide, pgvector)."""

import re
from typing import Protocol

from sqlalchemy import Connection, Engine, func, or_, select
from sqlalchemy.orm import Session

from aipm_agents.db import modeles as m
from aipm_agents.schemas import Passage, Role
from aipm_agents.vecteurs import Encodeur


class Recherche(Protocol):
    def chercher(self, question: str, projet_id: str, role: Role, k: int = 5) -> list[Passage]: ...


class RechercheVide:
    """Sans index : aucun passage, donc l'agent refuse poliment."""

    def chercher(self, question: str, projet_id: str, role: Role, k: int = 5) -> list[Passage]:
        return []


# Mots vides des questions : ils ne doivent pas compter dans la recherche par mots-clés
_MOTS_VIDES = (
    "a au aux avec c ce ces cest comment d dans de des du est et il je l la le les "
    "leur ma mon ne nous on ou par pas pour qu quel quelle quelles quels que qui "
    "quoi sa se son sont sur ta ton tu un une vous y the of to and in is what how "
    "which "
)
MOTS_VIDES = set(_MOTS_VIDES.split())
RRF_K = 60  # constante habituelle de la fusion RRF


def requete_mots_cles(question: str) -> str:
    """« C'est quoi le SPI ? » → « spi » ; les mots sont reliés par OU (|)."""
    mots = re.findall(r"\w+", question.lower())
    gardes = dict.fromkeys(m for m in mots if len(m) > 1 and m not in MOTS_VIDES)
    return " | ".join(gardes)


def fusionner(
    classements: list[list[int]], k: int, est_modele: dict[int, bool], k_modeles: int
) -> list[int]:
    """Fusion RRF de plusieurs classements, puis quota : au plus `k_modeles` modèles,
    le reste en cours et consignes (complété par l'autre groupe s'il en manque).

    RRF : chaque chunk gagne 1 / (60 + rang) dans chaque classement où il apparaît.
    Un chunk premier par mots-clés mais absent par le sens peut donc remonter."""
    points: dict[int, float] = {}
    for classement in classements:
        for rang, ident in enumerate(classement, start=1):
            points[ident] = points.get(ident, 0.0) + 1 / (RRF_K + rang)
    ordre = sorted(points, key=points.__getitem__, reverse=True)

    modeles = [i for i in ordre if est_modele[i]]
    autres = [i for i in ordre if not est_modele[i]]
    choisis = modeles[:k_modeles] + autres[: k - k_modeles]
    reste = [i for i in ordre if i not in choisis]
    choisis += reste[: k - len(choisis)]
    return sorted(choisis, key=points.__getitem__, reverse=True)


class RecherchePgvector:
    """Recherche hybride sur PostgreSQL : par le sens (pgvector) et par mots-clés
    (plein texte), fusionnées par RRF, avec un quota cours / modèles.

    Seules les sources communes (projet_id vide) et celles du projet en cours sont
    visibles : une équipe ne lit jamais les sources privées d'une autre.
    """

    CANDIDATS = 20  # chunks retenus par chaque recherche avant la fusion

    def __init__(self, base: Engine | Connection, encodeur: Encodeur, k_modeles: int = 2) -> None:
        self.base = base
        self.encodeur = encodeur
        self.k_modeles = k_modeles

    def chercher(self, question: str, projet_id: str, role: Role, k: int = 5) -> list[Passage]:
        vecteur = self.encodeur.encoder_question(question)
        # <=> de pgvector : distance cosinus (0 = même direction) ; score = 1 - distance
        distance = m.Passage.embedding.cosine_distance(vecteur)
        visibles = m.Source.projet_id.is_(None)
        if projet_id.isdigit():
            visibles = or_(visibles, m.Source.projet_id == int(projet_id))

        base = (
            select(
                m.Passage.id,
                m.Source.titre,
                m.Source.etiquette,
                m.Source.categorie,
                m.Passage.section,
                m.Passage.page,
                m.Passage.texte,
                (1 - distance).label("score"),
            )
            .join(m.Source, m.Passage.source_id == m.Source.id)
            .where(visibles)
            .limit(self.CANDIDATS)
        )
        par_sens = base.order_by(distance)
        classements_sql = [par_sens]
        mots = requete_mots_cles(question)
        if mots:
            tsquery = func.to_tsquery("simple", mots)
            classements_sql.append(
                base.where(m.Passage.texte_fts.op("@@")(tsquery)).order_by(
                    func.ts_rank_cd(m.Passage.texte_fts, tsquery).desc()
                )
            )

        lignes = {}
        classements = []
        with Session(self.base) as session:
            for requete in classements_sql:
                resultats = session.execute(requete).all()
                classements.append([ligne.id for ligne in resultats])
                lignes.update({ligne.id: ligne for ligne in resultats})

        est_modele = {i: ligne.categorie == "modele" for i, ligne in lignes.items()}
        retenus = fusionner(classements, k, est_modele, self.k_modeles)
        return [
            Passage(
                document=lignes[i].titre,
                section=lignes[i].section,
                texte=lignes[i].texte,
                score=min(max(float(lignes[i].score), 0.0), 1.0),
                etiquette=lignes[i].etiquette,
                page=lignes[i].page,
                categorie=lignes[i].categorie,
            )
            for i in retenus
        ]
