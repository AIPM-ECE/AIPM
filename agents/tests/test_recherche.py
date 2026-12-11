"""Teste la recherche sur la vraie base PostgreSQL, dans une transaction annulée à la fin :
rien n'est laissé dans la base. Sauté si la base n'est pas joignable (CI)."""

import pytest
from sqlalchemy import create_engine
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session

from aipm_agents.config import Reglages
from aipm_agents.db import modeles as m
from aipm_agents.recherche import RecherchePgvector
from aipm_agents.vecteurs import EncodeurFactice


@pytest.fixture
def connexion():
    moteur = create_engine(Reglages().database_url)
    try:
        conn = moteur.connect()
    except OperationalError:
        pytest.skip("base PostgreSQL non joignable")
    else:
        transaction = conn.begin()
        yield conn
        transaction.rollback()  # tout ce que le test a écrit disparaît
        conn.close()


def source_privee(session, projet, texte, encodeur):
    session.add(
        m.Source(
            titre=f"Charte de {projet.nom}",
            type="docx",
            etiquette="Bonne pratique générale",
            categorie="cours",
            empreinte=f"test-{projet.nom}",
            projet=projet,
            passages=[
                m.Passage(
                    section="Scope",
                    page=None,
                    texte=texte,
                    embedding=encodeur.encoder_passages([texte])[0],
                )
            ],
        )
    )


def test_sources_privees_visibles_seulement_dans_leur_projet(connexion):
    encodeur = EncodeurFactice()
    with Session(bind=connexion, join_transaction_mode="create_savepoint") as session:
        equipe_a, equipe_b = m.Projet(nom="Equipe A"), m.Projet(nom="Equipe B")
        session.add_all([equipe_a, equipe_b])
        texte = "zorglub perimetre secret du projet"
        source_privee(session, equipe_a, texte, encodeur)
        session.flush()
        id_a, id_b = str(equipe_a.id), str(equipe_b.id)

        recherche = RecherchePgvector(connexion, encodeur)
        trouves_a = recherche.chercher(texte, id_a, "membre")
        trouves_b = recherche.chercher(texte, id_b, "membre")

    assert trouves_a[0].document == "Charte de Equipe A"
    assert trouves_a[0].score > 0.99
    assert all(p.document != "Charte de Equipe A" for p in trouves_b)
