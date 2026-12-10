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
# Une question qui cherche un document à remplir a droit à plus de modèles
DEMANDE_DE_MODELE = re.compile(
    r"\b(documents?|mod[eè]les?|templates?|formulaires?|remplir|fiches?|canevas)\b", re.IGNORECASE
)


def quota_de_modeles(question: str, par_defaut: int, k: int) -> int:
    """« Quel document remplir pour… ? » : jusqu'à k - 1 modèles ; sinon `par_defaut`."""
    return k - 1 if DEMANDE_DE_MODELE.search(question) else par_defaut


def requete_mots_cles(question: str, seulement_sigles: bool = True) -> str:
    """« C'est quoi le SPI ? » → « spi » ; les mots sont reliés par OU (|).

    Par défaut, seuls les sigles et codes comptent (SPI, RACI, WBS, M1PBP26) : ils
    s'écrivent pareil en français et en anglais. Les mots français ordinaires
    (« projet », « document ») n'attrapent que nos rares sources en français et les
    font remonter partout (mesuré le 10/12 : hit@5 de 3/5 à 2/5)."""
    mots = re.findall(r"\w+", question)
    if seulement_sigles:
        mots = [m for m in mots if (m.isupper() and len(m) >= 2) or any(c.isdigit() for c in m)]
    gardes = dict.fromkeys(m.lower() for m in mots if len(m) > 1 and m.lower() not in MOTS_VIDES)
    return " | ".join(gardes)


def fusionner(
    classements: list[list[int]],
    k: int,
    est_modele: dict[int, bool],
    k_modeles: int,
    modeles_dabord: bool = False,
) -> list[int]:
    """Fusion RRF de plusieurs classements, puis quota : au plus `k_modeles` modèles,
    le reste en cours et consignes (complété par l'autre groupe s'il en manque).

    Les deux groupes sont cherchés à part : leurs points ne se comparent pas (le 1er
    modèle et le 1er cours ont les mêmes). On les range donc par groupe, les cours
    d'abord, sauf si la question demande un document (`modeles_dabord`).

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
    groupe = (lambda i: not est_modele[i]) if modeles_dabord else (lambda i: est_modele[i])
    return sorted(choisis, key=lambda i: (groupe(i), -points[i]))


class RecherchePgvector:
    """Recherche hybride sur PostgreSQL : par le sens (pgvector) et par mots-clés
    (plein texte), fusionnées par RRF, avec un quota cours / modèles.

    Seules les sources communes (projet_id vide) et celles du projet en cours sont
    visibles : une équipe ne lit jamais les sources privées d'une autre.
    """

    CANDIDATS = 20  # chunks retenus par chaque recherche avant la fusion

    def __init__(
        self,
        base: Engine | Connection,
        encodeur: Encodeur,
        k_modeles: int = 2,
        mots_cles: str = "sigles",  # "sigles", "tous" ou "aucun"
    ) -> None:
        self.base = base
        self.encodeur = encodeur
        self.k_modeles = k_modeles
        self.mots_cles = mots_cles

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
        classements_sql = [base.order_by(distance)]
        mots = (
            requete_mots_cles(question, seulement_sigles=self.mots_cles == "sigles")
            if self.mots_cles != "aucun"
            else ""
        )
        if mots:
            tsquery = func.to_tsquery("simple", mots)
            classements_sql.append(
                base.where(m.Passage.texte_fts.op("@@")(tsquery)).order_by(
                    func.ts_rank_cd(m.Passage.texte_fts, tsquery).desc()
                )
            )
        # Candidats cherchés séparément dans les modèles et dans le reste : les modèles
        # font deux tiers des chunks et, mélangés, ils prenaient presque tous les
        # candidats (« C'est quoi le SPI ? » : 2 chunks de cours sur 20).
        est_un_modele = m.Source.categorie == "modele"
        classements_sql = [
            requete.where(groupe)
            for requete in classements_sql
            for groupe in (est_un_modele, ~est_un_modele)
        ]

        lignes = {}
        classements = []
        premier_par_texte: dict[str, int] = {}
        with Session(self.base) as session:
            for requete in classements_sql:
                classement = []
                for ligne in session.execute(requete).all():
                    # Même texte dans deux sources (Workbook PBP et GPM1) : un seul exemplaire
                    ident = premier_par_texte.setdefault(ligne.texte, ligne.id)
                    lignes.setdefault(ident, ligne)
                    if ident not in classement:
                        classement.append(ident)
                classements.append(classement)

        est_modele = {i: ligne.categorie == "modele" for i, ligne in lignes.items()}
        k_modeles = quota_de_modeles(question, self.k_modeles, k)
        retenus = fusionner(
            classements,
            k,
            est_modele,
            k_modeles,
            modeles_dabord=bool(DEMANDE_DE_MODELE.search(question)),
        )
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
