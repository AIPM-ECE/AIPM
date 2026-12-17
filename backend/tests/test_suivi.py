"""Tableaux de bord, traitement des questions par le tuteur, sources."""

from dataclasses import replace
from datetime import datetime, timedelta

import pytest

from aipm_backend.comptes import QuestionVue, SourceVue
from aipm_backend.main import app
from aipm_backend.routes_suivi import fournir_encodeur
from aipm_backend.suivi import (
    LigneMessage,
    PassageVu,
    QuestionDetail,
    SourceDetail,
    calculer_tableau,
)

from .test_auth import client, entete  # noqa: F401  (fixture partagée)

MAINTENANT = datetime(2026, 12, 13, 15, 30)


def ligne(i, jours=0, heure=10, refus=False, confiance=0.8, bas=0, haut=0, doc="Syllabus"):
    return LigneMessage(
        id=i,
        role="membre" if i % 2 else "chef_de_projet",
        question=f"Question {i}",
        refus=refus,
        confiance=confiance,
        cree_le=(MAINTENANT - timedelta(days=jours)).replace(hour=heure),
        citations=[] if refus else [{"numero": 1, "document": doc}],
        pouces_haut=haut,
        pouces_bas=bas,
    )


def test_calcul_du_tableau():
    lignes = [
        ligne(1, heure=9),
        ligne(2, heure=9, refus=True, confiance=0.2),
        ligne(3, heure=14, bas=1, doc="PMBoK"),
        ligne(4, jours=3, haut=2),
        ligne(5, jours=10),  # semaine d'avant
        ligne(6, jours=9),
    ]
    t = calculer_tableau(lignes, MAINTENANT, total=40)
    assert t.questions_total == 40
    assert (t.questions_aujourdhui, t.questions_7j) == (3, 4)
    assert t.evolution_7j == 100.0  # 4 questions contre 2 la semaine d'avant
    assert t.taux_refus_7j == 25.0
    assert t.confiance_moyenne_7j == 80.0  # le refus n'entre pas dans la moyenne
    assert (t.avis_positifs, t.avis_negatifs, t.satisfaction) == (2, 1, 66.7)
    assert (t.refus_a_traiter, t.avis_a_traiter) == (1, 1)
    assert len(t.par_jour) == 14 and t.par_jour[-1].questions == 3 and t.par_jour[-1].refus == 1
    assert t.par_heure_aujourdhui[9] == 2 and t.par_heure_aujourdhui[14] == 1
    assert t.par_role_7j == {"membre": 2, "chef_de_projet": 2}
    assert t.sources_citees[0].document == "Syllabus" and t.sources_citees[0].citations == 2
    assert t.activite[0].question == "Question 3"  # la plus récente d'abord


def test_tableau_vide_sans_division_par_zero():
    t = calculer_tableau([], MAINTENANT, total=0)
    assert t.taux_refus_7j is None and t.satisfaction is None and t.evolution_7j is None


def test_tableau_selon_le_role(client):  # noqa: F811
    # Le faux dépôt compte « aujourd'hui » avec l'heure réelle : la question doit dater de maintenant.
    client.comptes.lignes = [replace(ligne(1), cree_le=datetime.now())]
    t = client.get("/tableau-de-bord", headers=entete(client, "admin")).json()
    assert t["questions_aujourdhui"] == 1 and t["comptes"]["admin"] == 1
    t = client.get("/tableau-de-bord", headers=entete(client, "tuteur")).json()
    assert t["comptes"] is None  # le tuteur ne voit pas les comptes
    assert client.get("/tableau-de-bord", headers=entete(client, "membre")).status_code == 403


def detail(i, refus=True):
    return QuestionDetail(
        id=i,
        projet="AIPM",
        role="membre",
        question="Note du QCM ?",
        reponse="",
        citations=[],
        confiance=0.1,
        refus=refus,
        cree_le=MAINTENANT,
        avis=[],
    )


@pytest.fixture
def file(client):  # noqa: F811
    c = client.comptes
    c.questions_vues = [
        QuestionVue(
            id=1, projet="AIPM", role="membre", question="Note du QCM ?", confiance=0.1, refus=True
        ),
        QuestionVue(
            id=2,
            projet="AIPM",
            role="membre",
            question="Gantt ?",
            confiance=0.7,
            refus=False,
            pouces_bas=1,
        ),
    ]
    c.details = {1: detail(1), 2: detail(2, refus=False)}
    return client


def test_le_tuteur_traite_un_refus(file):
    h = entete(file, "tuteur")
    assert [q["id"] for q in file.get("/tuteur/file?vue=refus", headers=h).json()] == [1]
    assert [q["id"] for q in file.get("/tuteur/file?vue=avis", headers=h).json()] == [2]
    assert file.get("/tuteur/questions/1", headers=h).json()["question"] == "Note du QCM ?"

    # Publier sans réponse est refusé
    r = file.post("/tuteur/questions/1/traiter", json={"action": "repondu"}, headers=h)
    assert r.status_code == 422
    r = file.post(
        "/tuteur/questions/1/traiter",
        json={"action": "repondu", "note": "  Voir le règlement des examens.  "},
        headers=h,
    )
    assert r.status_code == 200 and r.json()["traite_le"] is not None
    assert file.get("/tuteur/file?vue=refus", headers=h).json() == []
    assert [q["id"] for q in file.get("/tuteur/file?vue=traitees", headers=h).json()] == [1]

    # La réponse est publiée dans l'aide, sans rien sur la personne
    aide = file.get("/aide/reponses", headers=entete(file, "membre")).json()
    assert aide == [
        {
            "id": 1,
            "question": "Note du QCM ?",
            "reponse": "Voir le règlement des examens.",
            "traite_le": aide[0]["traite_le"],
        }
    ]

    # Rouvrir remet la question dans la file
    file.post("/tuteur/questions/1/traiter", json={"action": None}, headers=h)
    assert [q["id"] for q in file.get("/tuteur/file?vue=refus", headers=h).json()] == [1]
    assert file.get("/aide/reponses", headers=h).json() == []


def test_traitement_reserve_et_valide(file):
    corps = {"action": "hors_cadre"}
    m = entete(file, "membre")
    assert file.post("/tuteur/questions/1/traiter", json=corps, headers=m).status_code == 403
    h = entete(file, "tuteur")
    assert file.post("/tuteur/questions/9/traiter", json=corps, headers=h).status_code == 404
    r = file.post("/tuteur/questions/1/traiter", json={"action": "supprimer"}, headers=h)
    assert r.status_code == 422


# ---------- Sources ----------


@pytest.fixture
def sources(client):  # noqa: F811
    client.comptes.sources_vues = [
        SourceVue(
            id=1,
            titre="Syllabus",
            type="pdf",
            etiquette="Règle ECE",
            categorie="cours",
            version="1.0",
            passages=1,
        )
    ]
    client.comptes.sources_detail = {
        1: SourceDetail(
            id=1,
            titre="Syllabus",
            type="pdf",
            etiquette="Règle ECE",
            categorie="cours",
            version="1.0",
            ajoutee_le=None,
            passages=[PassageVu(section="Livrables", page=3, texte="Le plan au jalon 2.")],
        )
    }
    app.dependency_overrides[fournir_encodeur] = lambda: None
    return client


def test_tout_le_monde_lit_les_sources(sources):
    h = entete(sources, "membre")
    liste = sources.get("/sources", headers=h).json()
    assert liste["formats"] == [".docx", ".pdf", ".txt", ".xlsx"]
    assert liste["sources"][0]["titre"] == "Syllabus"
    assert sources.get("/sources/1", headers=h).json()["passages"][0]["page"] == 3
    assert sources.get("/sources/9", headers=h).status_code == 404


def envoyer(c, nom, contenu, role="admin", **champs):
    return c.post(
        "/admin/sources",
        files={"fichier": (nom, contenu)},
        data=champs,
        headers=entete(c, role),
    )


def test_admin_ajoute_une_source(sources):
    r = envoyer(sources, "Guide_risques.pdf", b"%PDF-1.7 ...", etiquette="Règle ECE")
    assert r.status_code == 201 and r.json() == {"statut": "ajouté", "titre": "Guide risques"}
    r = envoyer(sources, "notes.txt", "Réunion hebdo".encode(), titre="  Notes   de cours ")
    assert r.json()["titre"] == "Notes de cours"
    assert sources.comptes.ajouts == [
        ("Guide risques", ".pdf", "Règle ECE", "cours"),
        ("Notes de cours", ".txt", "Règle ECE", "cours"),
    ]


@pytest.mark.parametrize(
    "nom, contenu, code",
    [
        ("script.exe", b"MZ", 415),  # format non pris en charge
        ("image.png", b"\x89PNG", 415),
        ("faux.pdf", b"<html>", 415),  # extension qui ment
        ("faux.docx", b"%PDF-", 415),
        ("latin1.txt", "é".encode("latin-1"), 415),
        ("vide.pdf", b"", 422),
    ],
)
def test_ajout_refuse(sources, nom, contenu, code):
    reponse = envoyer(sources, nom, contenu)
    assert reponse.status_code == code
    assert sources.comptes.ajouts == []


def test_ajout_et_retrait_reserves_a_l_admin(sources):
    # Chaque requête est faite hors de l'assert : avec python -O, elle serait sinon sautée.
    tuteur = envoyer(sources, "a.pdf", b"%PDF-1", role="tuteur")
    assert tuteur.status_code == 403
    membre = sources.delete("/admin/sources/1", headers=entete(sources, "membre"))
    assert membre.status_code == 403
    h = entete(sources, "admin")
    retrait = sources.delete("/admin/sources/1", headers=h)
    assert retrait.status_code == 204
    second_retrait = sources.delete("/admin/sources/1", headers=h)
    assert second_retrait.status_code == 404
