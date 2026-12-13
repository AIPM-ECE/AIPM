"""Comptes, réglages de la plateforme et suivi pour le back office et l'espace tuteur.

Même principe que depot.py : une interface commune, la base PostgreSQL en vrai,
une version en mémoire pour les tests.
"""

from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Protocol

from pydantic import BaseModel
from sqlalchemy import Engine, func, select
from sqlalchemy.orm import Session

from aipm_agents.db import modeles as m
from aipm_agents.schemas import Role
from aipm_backend.suivi import (
    JOURS_SERIE,
    AvisVu,
    CitationVue,
    LigneMessage,
    PassageVu,
    QuestionDetail,
    ReponseTuteur,
    SourceDetail,
    Tableau,
    calculer_tableau,
)

ROLES: tuple[Role, ...] = ("membre", "chef_de_projet", "tuteur", "admin")


class CompteVu(BaseModel):
    """Ce qu'on montre d'un compte : jamais l'empreinte du mot de passe."""

    id: int
    nom: str
    email: str
    role: Role
    actif: bool
    cree_le: datetime | None = None
    derniere_connexion: datetime | None = None


class Compte(CompteVu):
    mot_de_passe: str | None = None

    def vu(self) -> CompteVu:
        return CompteVu(**self.model_dump(exclude={"mot_de_passe"}))


class Plateforme(BaseModel):
    """Réglages modifiables depuis le back office. None = valeur par défaut de l'API."""

    seuil_confiance: float | None = None
    message_accueil: str = ""
    maintenance: bool = False


class Statistiques(BaseModel):
    utilisateurs: dict[str, int]
    utilisateurs_actifs: int
    projets: int
    questions: int
    refus: int
    retours_positifs: int
    retours_negatifs: int


class QuestionVue(BaseModel):
    """Une question anonyme (le rôle, jamais la personne : décision RGPD du 09/12)."""

    id: int
    projet: str
    role: Role
    question: str
    confiance: float
    refus: bool
    cree_le: datetime | None = None
    pouces_bas: int = 0
    commentaires: list[str] = []
    reponse: str = ""
    traite_le: datetime | None = None
    action: str | None = None


class SourceVue(BaseModel):
    id: int
    titre: str
    type: str
    etiquette: str
    categorie: str
    version: str
    passages: int
    ajoutee_le: datetime | None = None


class DepotComptes(Protocol):
    def par_email(self, email: str) -> Compte | None: ...
    def par_id(self, compte_id: int) -> Compte | None: ...
    def lister(self) -> list[CompteVu]: ...
    def creer(self, nom: str, email: str, role: Role, mot_de_passe: str | None) -> CompteVu: ...
    def modifier(self, compte_id: int, champs: dict[str, Any]) -> CompteVu | None: ...
    def admins_actifs(self) -> int: ...
    def noter_connexion(self, compte_id: int) -> None: ...
    def plateforme(self) -> Plateforme: ...
    def enregistrer_plateforme(self, reglages: Plateforme) -> Plateforme: ...
    def statistiques(self) -> Statistiques: ...
    def questions(
        self,
        refus_seulement: bool,
        avec_avis_negatif: bool,
        limite: int,
        a_traiter: bool | None = None,
    ) -> list[QuestionVue]: ...
    def sources(self) -> list[SourceVue]: ...
    def tableau(self, admin: bool) -> Tableau: ...
    def question(self, message_id: int) -> QuestionDetail | None: ...
    def traiter(
        self, message_id: int, action: str | None, note: str | None
    ) -> QuestionDetail | None: ...
    def reponses_tuteurs(self, limite: int) -> list[ReponseTuteur]: ...
    def source(self, source_id: int) -> SourceDetail | None: ...
    def ajouter_source(
        self, chemin: Path, titre: str, etiquette: str, categorie: str, encodeur: Any
    ) -> str: ...
    def supprimer_source(self, source_id: int) -> bool: ...


def _compte(u: m.Utilisateur) -> Compte:
    return Compte(
        id=u.id,
        nom=u.nom,
        email=u.email,
        role=u.role,
        actif=u.actif,
        cree_le=u.cree_le,
        derniere_connexion=u.derniere_connexion,
        mot_de_passe=u.mot_de_passe,
    )


class DepotComptesSQL:
    def __init__(self, moteur: Engine) -> None:
        self.moteur = moteur

    def par_email(self, email: str) -> Compte | None:
        with Session(self.moteur) as session:
            u = session.scalar(
                select(m.Utilisateur).where(func.lower(m.Utilisateur.email) == email.lower())
            )
            return _compte(u) if u else None

    def par_id(self, compte_id: int) -> Compte | None:
        with Session(self.moteur) as session:
            u = session.get(m.Utilisateur, compte_id)
            return _compte(u) if u else None

    def lister(self) -> list[CompteVu]:
        with Session(self.moteur) as session:
            comptes = session.scalars(select(m.Utilisateur).order_by(m.Utilisateur.nom))
            return [_compte(u).vu() for u in comptes]

    def creer(self, nom: str, email: str, role: Role, mot_de_passe: str | None) -> CompteVu:
        with Session(self.moteur) as session, session.begin():
            u = m.Utilisateur(
                nom=nom, email=email.lower(), role=role, actif=True, mot_de_passe=mot_de_passe
            )
            session.add(u)
            session.flush()
            session.refresh(u)
            return _compte(u).vu()

    def modifier(self, compte_id: int, champs: dict[str, Any]) -> CompteVu | None:
        with Session(self.moteur) as session, session.begin():
            u = session.get(m.Utilisateur, compte_id)
            if u is None:
                return None
            for cle, valeur in champs.items():
                setattr(u, cle, valeur)
            session.flush()
            return _compte(u).vu()

    def admins_actifs(self) -> int:
        with Session(self.moteur) as session:
            return session.scalar(
                select(func.count())
                .select_from(m.Utilisateur)
                .where(m.Utilisateur.role == "admin", m.Utilisateur.actif.is_(True))
            )

    def noter_connexion(self, compte_id: int) -> None:
        with Session(self.moteur) as session, session.begin():
            u = session.get(m.Utilisateur, compte_id)
            if u is not None:
                u.derniere_connexion = func.now()

    def plateforme(self) -> Plateforme:
        with Session(self.moteur) as session:
            p = session.get(m.Parametre, "plateforme")
            return Plateforme(**p.valeur) if p else Plateforme()

    def enregistrer_plateforme(self, reglages: Plateforme) -> Plateforme:
        with Session(self.moteur) as session, session.begin():
            p = session.get(m.Parametre, "plateforme")
            if p is None:
                session.add(m.Parametre(cle="plateforme", valeur=reglages.model_dump()))
            else:
                p.valeur = reglages.model_dump()
        return reglages

    def statistiques(self) -> Statistiques:
        with Session(self.moteur) as session:
            par_role = dict.fromkeys(ROLES, 0)
            for role, nombre in session.execute(
                select(m.Utilisateur.role, func.count()).group_by(m.Utilisateur.role)
            ):
                par_role[role] = nombre

            def compter(requete) -> int:
                return session.scalar(requete) or 0

            return Statistiques(
                utilisateurs=par_role,
                utilisateurs_actifs=compter(
                    select(func.count())
                    .select_from(m.Utilisateur)
                    .where(m.Utilisateur.actif.is_(True))
                ),
                projets=compter(select(func.count()).select_from(m.Projet)),
                questions=compter(select(func.count()).select_from(m.Message)),
                refus=compter(
                    select(func.count()).select_from(m.Message).where(m.Message.refus.is_(True))
                ),
                retours_positifs=compter(
                    select(func.count()).select_from(m.Retour).where(m.Retour.pouce == 1)
                ),
                retours_negatifs=compter(
                    select(func.count()).select_from(m.Retour).where(m.Retour.pouce == -1)
                ),
            )

    def questions(
        self,
        refus_seulement: bool,
        avec_avis_negatif: bool,
        limite: int,
        a_traiter: bool | None = None,
    ) -> list[QuestionVue]:
        with Session(self.moteur) as session:
            requete = (
                select(m.Message, m.Projet.nom)
                .join(m.Projet)
                .order_by(m.Message.cree_le.desc())
                .limit(limite)
            )
            if refus_seulement:
                requete = requete.where(m.Message.refus.is_(True))
            if avec_avis_negatif:
                requete = requete.where(
                    m.Message.retours.any(m.Retour.pouce == -1)  # type: ignore[attr-defined]
                )
            if a_traiter is True:
                requete = requete.where(m.Message.traite_le.is_(None))
            elif a_traiter is False:
                requete = requete.where(m.Message.traite_le.is_not(None))
            vues = []
            for message, projet in session.execute(requete):
                negatifs = [r for r in message.retours if r.pouce == -1]
                vues.append(
                    QuestionVue(
                        id=message.id,
                        projet=projet,
                        role=message.role,
                        question=message.question,
                        confiance=message.confiance,
                        refus=message.refus,
                        cree_le=message.cree_le,
                        pouces_bas=len(negatifs),
                        commentaires=[r.commentaire for r in negatifs if r.commentaire],
                        reponse=message.reponse[:400],
                        traite_le=message.traite_le,
                        action=message.action_tuteur,
                    )
                )
            return vues

    def sources(self) -> list[SourceVue]:
        with Session(self.moteur) as session:
            requete = (
                select(m.Source, func.count(m.Passage.id))
                .outerjoin(m.Passage)
                .group_by(m.Source.id)
                .order_by(m.Source.titre)
            )
            return [
                SourceVue(
                    id=s.id,
                    titre=s.titre,
                    type=s.type,
                    etiquette=s.etiquette,
                    categorie=s.categorie,
                    version=s.version,
                    passages=nombre,
                    ajoutee_le=s.ajoutee_le,
                )
                for s, nombre in session.execute(requete)
            ]

    # ---------- Tableaux de bord, traitement, sources ----------

    def tableau(self, admin: bool) -> Tableau:
        with Session(self.moteur) as session:
            # L'heure de la base, pour que « aujourd'hui » soit celui des dates enregistrées
            maintenant = session.scalar(select(func.localtimestamp()))
            depuis = maintenant - timedelta(days=JOURS_SERIE)
            haut = (
                select(func.count())
                .where(m.Retour.message_id == m.Message.id, m.Retour.pouce == 1)
                .scalar_subquery()
            )
            bas = (
                select(func.count())
                .where(m.Retour.message_id == m.Message.id, m.Retour.pouce == -1)
                .scalar_subquery()
            )
            requete = select(
                m.Message.id,
                m.Message.role,
                m.Message.question,
                m.Message.refus,
                m.Message.confiance,
                m.Message.cree_le,
                m.Message.citations,
                m.Message.traite_le,
                haut,
                bas,
            ).where(m.Message.cree_le >= depuis)
            lignes = [LigneMessage(*ligne) for ligne in session.execute(requete)]
            total = session.scalar(select(func.count()).select_from(m.Message)) or 0
            vue = calculer_tableau(lignes, maintenant, total)
            # Refus et avis encore à traiter, même plus anciens que la série
            vue.refus_a_traiter = session.scalar(
                select(func.count())
                .select_from(m.Message)
                .where(m.Message.refus.is_(True), m.Message.traite_le.is_(None))
            )
            vue.avis_a_traiter = session.scalar(
                select(func.count())
                .select_from(m.Message)
                .where(
                    m.Message.traite_le.is_(None),
                    m.Message.retours.any(m.Retour.pouce == -1),  # type: ignore[attr-defined]
                )
            )
            if admin:
                stats = self.statistiques()
                vue.comptes = stats.utilisateurs
                vue.projets = stats.projets
                vue.connectes_7j = session.scalar(
                    select(func.count())
                    .select_from(m.Utilisateur)
                    .where(m.Utilisateur.derniere_connexion >= maintenant - timedelta(days=7))
                )
                vue.sources = session.scalar(select(func.count()).select_from(m.Source))
                vue.passages = session.scalar(select(func.count()).select_from(m.Passage))
            return vue

    def _detail(self, session: Session, message: m.Message) -> QuestionDetail:
        return QuestionDetail(
            id=message.id,
            projet=message.projet.nom,
            role=message.role,
            question=message.question,
            reponse=message.reponse,
            citations=[CitationVue(**c) for c in message.citations or []],
            confiance=message.confiance,
            refus=message.refus,
            cree_le=message.cree_le,
            avis=[
                AvisVu(pouce=r.pouce, commentaire=r.commentaire, cree_le=r.cree_le)
                for r in message.retours
            ],
            traite_le=message.traite_le,
            action=message.action_tuteur,
            note_tuteur=message.note_tuteur,
        )

    def question(self, message_id: int) -> QuestionDetail | None:
        with Session(self.moteur) as session:
            message = session.get(m.Message, message_id)
            return self._detail(session, message) if message else None

    def traiter(
        self, message_id: int, action: str | None, note: str | None
    ) -> QuestionDetail | None:
        with Session(self.moteur) as session, session.begin():
            message = session.get(m.Message, message_id)
            if message is None:
                return None
            message.action_tuteur = action
            message.note_tuteur = note if action else None
            message.traite_le = session.scalar(select(func.localtimestamp())) if action else None
            session.flush()
            return self._detail(session, message)

    def reponses_tuteurs(self, limite: int) -> list[ReponseTuteur]:
        with Session(self.moteur) as session:
            requete = (
                select(m.Message)
                .where(m.Message.action_tuteur == "repondu", m.Message.note_tuteur.is_not(None))
                .order_by(m.Message.traite_le.desc())
                .limit(limite)
            )
            return [
                ReponseTuteur(
                    id=x.id, question=x.question, reponse=x.note_tuteur or "", traite_le=x.traite_le
                )
                for x in session.scalars(requete)
            ]

    def source(self, source_id: int) -> SourceDetail | None:
        with Session(self.moteur) as session:
            s = session.get(m.Source, source_id)
            if s is None:
                return None
            passages = session.scalars(
                select(m.Passage).where(m.Passage.source_id == s.id).order_by(m.Passage.id)
            )
            return SourceDetail(
                id=s.id,
                titre=s.titre,
                type=s.type,
                etiquette=s.etiquette,
                categorie=s.categorie,
                version=s.version,
                ajoutee_le=s.ajoutee_le,
                passages=[
                    PassageVu(section=p.section, page=p.page, texte=p.texte) for p in passages
                ],
            )

    def ajouter_source(
        self, chemin: Path, titre: str, etiquette: str, categorie: str, encodeur: Any
    ) -> str:
        from aipm_ingestion.catalogue import Document
        from aipm_ingestion.indexer import indexer_document

        document = Document("ADMIN", titre, chemin, etiquette, categorie)
        with Session(self.moteur) as session:
            return indexer_document(session, document, encodeur)

    def supprimer_source(self, source_id: int) -> bool:
        with Session(self.moteur) as session, session.begin():
            s = session.get(m.Source, source_id)
            if s is None:
                return False
            session.delete(s)  # ses passages partent avec elle (cascade)
            return True


class DepotComptesMemoire:
    """Pour les tests : mêmes méthodes, rien n'est écrit dans la base."""

    def __init__(self) -> None:
        self.comptes: list[Compte] = []
        self.reglages = Plateforme()
        self.questions_vues: list[QuestionVue] = []
        self.sources_vues: list[SourceVue] = []
        self.details: dict[int, QuestionDetail] = {}
        self.lignes: list[LigneMessage] = []
        self.sources_detail: dict[int, SourceDetail] = {}
        self.ajouts: list[
            tuple[str, str, str, str]
        ] = []  # (titre, extension, étiquette, catégorie)

    def par_email(self, email: str) -> Compte | None:
        return next((c for c in self.comptes if c.email == email.lower()), None)

    def par_id(self, compte_id: int) -> Compte | None:
        return next((c for c in self.comptes if c.id == compte_id), None)

    def lister(self) -> list[CompteVu]:
        return [c.vu() for c in sorted(self.comptes, key=lambda c: c.nom)]

    def creer(self, nom: str, email: str, role: Role, mot_de_passe: str | None) -> CompteVu:
        compte = Compte(
            id=len(self.comptes) + 1,
            nom=nom,
            email=email.lower(),
            role=role,
            actif=True,
            cree_le=datetime.now(),
            mot_de_passe=mot_de_passe,
        )
        self.comptes.append(compte)
        return compte.vu()

    def modifier(self, compte_id: int, champs: dict[str, Any]) -> CompteVu | None:
        compte = self.par_id(compte_id)
        if compte is None:
            return None
        for cle, valeur in champs.items():
            setattr(compte, cle, valeur)
        return compte.vu()

    def admins_actifs(self) -> int:
        return sum(1 for c in self.comptes if c.role == "admin" and c.actif)

    def noter_connexion(self, compte_id: int) -> None:
        compte = self.par_id(compte_id)
        if compte is not None:
            compte.derniere_connexion = datetime.now()

    def plateforme(self) -> Plateforme:
        return self.reglages

    def enregistrer_plateforme(self, reglages: Plateforme) -> Plateforme:
        self.reglages = reglages
        return reglages

    def statistiques(self) -> Statistiques:
        par_role = dict.fromkeys(ROLES, 0)
        for c in self.comptes:
            par_role[c.role] += 1
        return Statistiques(
            utilisateurs=par_role,
            utilisateurs_actifs=sum(1 for c in self.comptes if c.actif),
            projets=0,
            questions=len(self.questions_vues),
            refus=sum(1 for q in self.questions_vues if q.refus),
            retours_positifs=0,
            retours_negatifs=sum(q.pouces_bas for q in self.questions_vues),
        )

    def questions(
        self,
        refus_seulement: bool,
        avec_avis_negatif: bool,
        limite: int,
        a_traiter: bool | None = None,
    ) -> list[QuestionVue]:
        vues = [
            q
            for q in self.questions_vues
            if (q.refus or not refus_seulement)
            and (q.pouces_bas or not avec_avis_negatif)
            and (a_traiter is None or (q.traite_le is None) == a_traiter)
        ]
        return vues[:limite]

    def sources(self) -> list[SourceVue]:
        return list(self.sources_vues)

    def tableau(self, admin: bool) -> Tableau:
        vue = calculer_tableau(self.lignes, datetime.now(), len(self.lignes))
        if admin:
            stats = self.statistiques()
            vue.comptes, vue.projets, vue.connectes_7j = stats.utilisateurs, 0, 0
            vue.sources = len(self.sources_vues)
            vue.passages = sum(s.passages for s in self.sources_vues)
        return vue

    def question(self, message_id: int) -> QuestionDetail | None:
        return self.details.get(message_id)

    def traiter(
        self, message_id: int, action: str | None, note: str | None
    ) -> QuestionDetail | None:
        detail = self.details.get(message_id)
        if detail is None:
            return None
        detail.action = action  # type: ignore[assignment]
        detail.note_tuteur = note if action else None
        detail.traite_le = datetime.now() if action else None
        for q in self.questions_vues:
            if q.id == message_id:
                q.traite_le, q.action = detail.traite_le, action
        return detail

    def reponses_tuteurs(self, limite: int) -> list[ReponseTuteur]:
        return [
            ReponseTuteur(
                id=d.id, question=d.question, reponse=d.note_tuteur, traite_le=d.traite_le
            )
            for d in self.details.values()
            if d.action == "repondu" and d.note_tuteur
        ][:limite]

    def source(self, source_id: int) -> SourceDetail | None:
        return self.sources_detail.get(source_id)

    def ajouter_source(
        self, chemin: Path, titre: str, etiquette: str, categorie: str, encodeur: Any
    ) -> str:
        self.ajouts.append((titre, chemin.suffix, etiquette, categorie))
        return "ajouté"

    def supprimer_source(self, source_id: int) -> bool:
        avant = len(self.sources_vues)
        self.sources_vues = [s for s in self.sources_vues if s.id != source_id]
        return len(self.sources_vues) < avant
