"""Tables de la base AIPM (PostgreSQL + pgvector).

Chaque classe est une table, chaque attribut `Mapped[...]` une colonne.
Partie projet : utilisateurs, projets, membres, messages, retours.
Partie connaissance : sources, passages.
"""

from datetime import datetime
from typing import get_args

from pgvector.sqlalchemy import Vector
from sqlalchemy import (
    JSON,
    CheckConstraint,
    Computed,
    Enum,
    ForeignKey,
    Index,
    String,
    Text,
    func,
)
from sqlalchemy.dialects.postgresql import TSVECTOR
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship

from aipm_agents.schemas import Categorie, Etiquette, Role

DIMENSION = 768  # taille des vecteurs de multilingual-e5-base

# Valeurs autorisées, reprises des schémas de l'API pour ne pas les écrire deux fois
ROLES = Enum(*get_args(Role), name="role", native_enum=False, create_constraint=True)
ETIQUETTES = Enum(*get_args(Etiquette), name="etiquette", native_enum=False, create_constraint=True)
CATEGORIES = Enum(*get_args(Categorie), name="categorie", native_enum=False, create_constraint=True)


class Base(DeclarativeBase):
    pass


# ---------- Partie projet ----------


class Utilisateur(Base):
    __tablename__ = "utilisateurs"

    id: Mapped[int] = mapped_column(primary_key=True)
    nom: Mapped[str] = mapped_column(String(120))
    email: Mapped[str] = mapped_column(String(255), unique=True)
    # Empreinte scrypt du mot de passe (jamais le mot de passe). Vide pour un compte
    # qui ne se connectera que par l'ECE (Entra ID) ou Moodle (LTI).
    mot_de_passe: Mapped[str | None] = mapped_column(String(255))
    # Rôle sur la plateforme (accès au back office, à l'espace tuteur). Le rôle dans un
    # projet reste porté par Membre.
    role: Mapped[str] = mapped_column(ROLES, server_default="membre")
    actif: Mapped[bool] = mapped_column(server_default="true")
    cree_le: Mapped[datetime] = mapped_column(server_default=func.now())
    derniere_connexion: Mapped[datetime | None]

    adhesions: Mapped[list["Membre"]] = relationship(back_populates="utilisateur")


class Projet(Base):
    __tablename__ = "projets"

    id: Mapped[int] = mapped_column(primary_key=True)
    nom: Mapped[str] = mapped_column(String(200))
    phase: Mapped[str] = mapped_column(String(50), default="cadrage")
    cree_le: Mapped[datetime] = mapped_column(server_default=func.now())

    membres: Mapped[list["Membre"]] = relationship(back_populates="projet")
    messages: Mapped[list["Message"]] = relationship(back_populates="projet")
    sources: Mapped[list["Source"]] = relationship(back_populates="projet")


class Membre(Base):
    """Le lien utilisateur ↔ projet. Le rôle appartient au lien : on peut être
    chef de projet dans un projet et simple membre dans un autre."""

    __tablename__ = "membres"

    utilisateur_id: Mapped[int] = mapped_column(
        ForeignKey("utilisateurs.id", ondelete="CASCADE"), primary_key=True
    )
    projet_id: Mapped[int] = mapped_column(
        ForeignKey("projets.id", ondelete="CASCADE"), primary_key=True
    )
    role: Mapped[str] = mapped_column(ROLES)

    utilisateur: Mapped[Utilisateur] = relationship(back_populates="adhesions")
    projet: Mapped[Projet] = relationship(back_populates="membres")


class Message(Base):
    """Une question et sa réponse dans un projet. Anonyme : pas d'utilisateur_id,
    seulement le rôle de la personne (décision RGPD du 09/12)."""

    __tablename__ = "messages"
    __table_args__ = (Index("ix_messages_cree_le", "cree_le"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    projet_id: Mapped[int] = mapped_column(ForeignKey("projets.id", ondelete="CASCADE"))
    role: Mapped[str] = mapped_column(ROLES)
    question: Mapped[str] = mapped_column(Text)
    reponse: Mapped[str] = mapped_column(Text)
    citations: Mapped[list] = mapped_column(JSON, default=list)
    confiance: Mapped[float]
    refus: Mapped[bool] = mapped_column(default=False)
    cree_le: Mapped[datetime] = mapped_column(server_default=func.now())
    # Traitement par un tuteur (refus ou avis négatif) : réponse publiée, source à ajouter…
    traite_le: Mapped[datetime | None]
    action_tuteur: Mapped[str | None] = mapped_column(String(30))
    note_tuteur: Mapped[str | None] = mapped_column(Text)

    projet: Mapped[Projet] = relationship(back_populates="messages")
    retours: Mapped[list["Retour"]] = relationship(back_populates="message")


class Retour(Base):
    """Pouce haut (+1) ou bas (-1) sur une réponse, anonyme lui aussi."""

    __tablename__ = "retours"

    id: Mapped[int] = mapped_column(primary_key=True)
    message_id: Mapped[int] = mapped_column(ForeignKey("messages.id", ondelete="CASCADE"))
    pouce: Mapped[int]
    commentaire: Mapped[str | None] = mapped_column(Text)
    cree_le: Mapped[datetime] = mapped_column(server_default=func.now())

    message: Mapped[Message] = relationship(back_populates="retours")

    __table_args__ = (CheckConstraint("pouce IN (-1, 1)", name="pouce_valide"),)


class Parametre(Base):
    """Réglage de la plateforme modifiable depuis le back office (seuil de confiance,
    message d'accueil, maintenance). Absent = valeur par défaut de l'application."""

    __tablename__ = "parametres"

    cle: Mapped[str] = mapped_column(String(60), primary_key=True)
    valeur: Mapped[dict] = mapped_column(JSON)
    modifie_le: Mapped[datetime] = mapped_column(server_default=func.now(), onupdate=func.now())


# ---------- Partie connaissance ----------


class Source(Base):
    """Un document validé. projet_id vide = source commune à tous les projets ;
    sinon, source privée du projet (cahier des charges, détails)."""

    __tablename__ = "sources"

    id: Mapped[int] = mapped_column(primary_key=True)
    titre: Mapped[str] = mapped_column(String(300))
    type: Mapped[str] = mapped_column(String(10))  # pdf, docx, xlsx
    etiquette: Mapped[str] = mapped_column(ETIQUETTES)
    # server_default : les sources déjà en base reçoivent « cours » lors de la migration
    categorie: Mapped[str] = mapped_column(CATEGORIES, server_default="cours")
    version: Mapped[str] = mapped_column(String(30), default="1.0")
    empreinte: Mapped[str] = mapped_column(
        String(64), unique=True
    )  # SHA-256 du texte extrait (voir l'ingestion)
    projet_id: Mapped[int | None] = mapped_column(ForeignKey("projets.id", ondelete="CASCADE"))
    ajoutee_le: Mapped[datetime] = mapped_column(server_default=func.now())

    projet: Mapped[Projet | None] = relationship(back_populates="sources")
    passages: Mapped[list["Passage"]] = relationship(
        back_populates="source", cascade="all, delete-orphan"
    )


class Passage(Base):
    """Un extrait de source et son vecteur. (Rien à voir avec schemas.Passage,
    qui est l'objet renvoyé par la recherche.)"""

    __tablename__ = "passages"

    id: Mapped[int] = mapped_column(primary_key=True)
    source_id: Mapped[int] = mapped_column(ForeignKey("sources.id", ondelete="CASCADE"))
    section: Mapped[str] = mapped_column(String(300), default="")
    page: Mapped[int | None]
    texte: Mapped[str] = mapped_column(Text)
    embedding: Mapped[list[float]] = mapped_column(Vector(DIMENSION))
    # Mots du texte pour la recherche par mots-clés, calculés par PostgreSQL lui-même.
    # Configuration « simple » : pas de racinisation, adaptée aux sigles (SPI, RACI, WBS)
    # et à des sources en deux langues.
    texte_fts: Mapped[str] = mapped_column(
        TSVECTOR, Computed("to_tsvector('simple', texte)", persisted=True)
    )

    source: Mapped[Source] = relationship(back_populates="passages")

    __table_args__ = (
        # Index HNSW : retrouve vite les vecteurs les plus proches (distance cosinus)
        Index(
            "ix_passages_embedding",
            "embedding",
            postgresql_using="hnsw",
            postgresql_ops={"embedding": "vector_cosine_ops"},
        ),
        # Index GIN : retrouve vite les passages qui contiennent un mot
        Index("ix_passages_texte_fts", "texte_fts", postgresql_using="gin"),
    )
