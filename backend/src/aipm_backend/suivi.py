"""Tableaux de bord en temps réel, traitement des refus par le tuteur et lecture des sources.

Les chiffres sont calculés à partir des vraies questions enregistrées (anonymes : le rôle,
jamais la personne). Le calcul est une fonction pure, partagée par la base et par la
version en mémoire des tests.
"""

from collections import Counter
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Literal

from pydantic import BaseModel, Field

from aipm_agents.schemas import Role

# Ce que le tuteur peut faire d'une question refusée ou mal notée
Action = Literal["repondu", "source_manquante", "hors_cadre"]
ACTIONS: dict[str, str] = {
    "repondu": "Réponse du tuteur publiée",
    "source_manquante": "Source à ajouter",
    "hors_cadre": "Refus justifié (hors cadre)",
}
JOURS_SERIE = 14


@dataclass
class LigneMessage:
    """Une question enregistrée, réduite à ce dont les tableaux de bord ont besoin."""

    id: int
    role: str
    question: str
    refus: bool
    confiance: float
    cree_le: datetime
    citations: list[dict] = field(default_factory=list)
    traite_le: datetime | None = None
    pouces_haut: int = 0
    pouces_bas: int = 0


class Jour(BaseModel):
    jour: str  # AAAA-MM-JJ
    questions: int
    refus: int


class Activite(BaseModel):
    id: int
    role: Role
    question: str
    refus: bool
    confiance: float
    cree_le: datetime
    pouces_bas: int


class SourceCitee(BaseModel):
    document: str
    citations: int


class Tableau(BaseModel):
    genere_le: datetime
    questions_total: int
    questions_aujourdhui: int
    questions_7j: int
    evolution_7j: float | None  # en %, par rapport aux 7 jours d'avant ; None sans base
    taux_refus_7j: float | None
    confiance_moyenne_7j: float | None
    satisfaction: float | None  # part des pouces hauts parmi les avis
    avis_positifs: int
    avis_negatifs: int
    refus_a_traiter: int
    avis_a_traiter: int
    par_jour: list[Jour]
    par_role_7j: dict[str, int]
    par_heure_aujourdhui: list[int]
    sources_citees: list[SourceCitee]
    activite: list[Activite]
    # Réservé à l'admin (None pour le tuteur)
    comptes: dict[str, int] | None = None
    connectes_7j: int | None = None
    projets: int | None = None
    sources: int | None = None
    passages: int | None = None


def _pourcent(part: int, total: int) -> float | None:
    return round(100 * part / total, 1) if total else None


def calculer_tableau(lignes: list[LigneMessage], maintenant: datetime, total: int) -> Tableau:
    """`lignes` : les questions des JOURS_SERIE derniers jours ; `total` : depuis le début."""
    debut_jour = maintenant.replace(hour=0, minute=0, second=0, microsecond=0)
    il_y_a_7j = maintenant - timedelta(days=7)
    il_y_a_14j = maintenant - timedelta(days=14)
    semaine = [lg for lg in lignes if lg.cree_le >= il_y_a_7j]
    semaine_avant = [lg for lg in lignes if il_y_a_14j <= lg.cree_le < il_y_a_7j]
    aujourdhui = [lg for lg in lignes if lg.cree_le >= debut_jour]
    repondues = [lg for lg in semaine if not lg.refus]

    jours = [(debut_jour - timedelta(days=i)).date() for i in range(JOURS_SERIE - 1, -1, -1)]
    par_jour = {j: [0, 0] for j in jours}
    for lg in lignes:
        if lg.cree_le.date() in par_jour:
            par_jour[lg.cree_le.date()][0] += 1
            par_jour[lg.cree_le.date()][1] += lg.refus

    heures = [0] * 24
    for lg in aujourdhui:
        heures[lg.cree_le.hour] += 1

    citees: Counter[str] = Counter()
    for lg in semaine:
        for c in lg.citations:
            if c.get("document"):
                citees[c["document"]] += 1

    haut = sum(lg.pouces_haut for lg in lignes)
    bas = sum(lg.pouces_bas for lg in lignes)
    evolution = None
    if semaine_avant:
        evolution = round(100 * (len(semaine) - len(semaine_avant)) / len(semaine_avant), 1)

    recentes = sorted(lignes, key=lambda lg: lg.cree_le, reverse=True)[:8]
    return Tableau(
        genere_le=maintenant,
        questions_total=total,
        questions_aujourdhui=len(aujourdhui),
        questions_7j=len(semaine),
        evolution_7j=evolution,
        taux_refus_7j=_pourcent(sum(lg.refus for lg in semaine), len(semaine)),
        confiance_moyenne_7j=(
            round(100 * sum(lg.confiance for lg in repondues) / len(repondues), 1)
            if repondues
            else None
        ),
        satisfaction=_pourcent(haut, haut + bas),
        avis_positifs=haut,
        avis_negatifs=bas,
        refus_a_traiter=sum(1 for lg in lignes if lg.refus and lg.traite_le is None),
        avis_a_traiter=sum(1 for lg in lignes if lg.pouces_bas and lg.traite_le is None),
        par_jour=[Jour(jour=j.isoformat(), questions=q, refus=r) for j, (q, r) in par_jour.items()],
        par_role_7j=dict(Counter(lg.role for lg in semaine)),
        par_heure_aujourdhui=heures,
        sources_citees=[SourceCitee(document=d, citations=n) for d, n in citees.most_common(6)],
        activite=[
            Activite(
                id=lg.id,
                role=lg.role,  # type: ignore[arg-type]
                question=lg.question[:160],
                refus=lg.refus,
                confiance=lg.confiance,
                cree_le=lg.cree_le,
                pouces_bas=lg.pouces_bas,
            )
            for lg in recentes
        ],
    )


class Traitement(BaseModel):
    """`action` à null rouvre la question."""

    action: Action | None
    note: str | None = Field(default=None, max_length=4000, pattern=r"^[^\x00]*$")


class CitationVue(BaseModel):
    numero: int
    document: str
    section: str = ""
    page: int | None = None
    extrait: str = ""


class AvisVu(BaseModel):
    pouce: int
    commentaire: str | None
    cree_le: datetime | None


class QuestionDetail(BaseModel):
    id: int
    projet: str
    role: Role
    question: str
    reponse: str
    citations: list[CitationVue]
    confiance: float
    refus: bool
    cree_le: datetime | None
    avis: list[AvisVu]
    traite_le: datetime | None = None
    action: Action | None = None
    note_tuteur: str | None = None


class ReponseTuteur(BaseModel):
    """Question traitée, publiée dans l'aide (anonyme)."""

    id: int
    question: str
    reponse: str
    traite_le: datetime | None


class PassageVu(BaseModel):
    section: str
    page: int | None
    texte: str


class SourceDetail(BaseModel):
    id: int
    titre: str
    type: str
    etiquette: str
    categorie: str
    version: str
    ajoutee_le: datetime | None
    passages: list[PassageVu]
