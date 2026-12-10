"""Le jeu de 60 questions respecte le format décrit dans eval/README.md."""

import re
from collections import Counter

import pytest
from evaluer import ETIQUETTES, ROLES, THEMES, charger_questions, documents_attendus


@pytest.fixture(scope="module")
def questions():
    return charger_questions()


def test_soixante_questions_dont_dix_hors_perimetre(questions):
    assert len(questions) == 60
    assert Counter(q["doit_refuser"] for q in questions) == {"non": 50, "oui": 10}


def test_identifiants_q01_a_q60_uniques_et_dans_l_ordre(questions):
    assert [q["id"] for q in questions] == [f"Q{i:02d}" for i in range(1, 61)]


def test_questions_uniques_et_non_vides(questions):
    textes = [q["question"].strip().lower() for q in questions]
    assert all(textes)
    assert len(set(textes)) == len(textes)


def test_valeurs_autorisees(questions):
    for q in questions:
        assert q["role"] in ROLES, q["id"]
        assert q["theme"] in THEMES, q["id"]
        assert q["doit_refuser"] in {"oui", "non"}, q["id"]
        assert q["reponse_reference"].strip(), q["id"]


def test_hors_perimetre_si_et_seulement_si_refus_attendu(questions):
    for q in questions:
        assert (q["theme"] == "hors périmètre") == (q["doit_refuser"] == "oui"), q["id"]


def test_questions_a_repondre_ont_source_et_etiquette(questions):
    for q in questions:
        if q["doit_refuser"] == "oui":
            assert not q["sources_attendues"] and not q["etiquette_attendue"], q["id"]
        else:
            assert documents_attendus(q), q["id"]
            assert q["etiquette_attendue"] in ETIQUETTES, q["id"]


def test_regles_ece_etiquetees_regle_ece(questions):
    for q in questions:
        if q["theme"] == "règles ECE":
            assert q["etiquette_attendue"] == "Règle ECE", q["id"]


def test_tous_les_themes_sont_couverts(questions):
    assert {q["theme"] for q in questions} == THEMES


def test_format_des_sources(questions):
    motif = re.compile(r"^[^;>]+( > [^;>]+)?( ; [^;>]+( > [^;>]+)?)*$")
    for q in questions:
        if q["sources_attendues"]:
            assert motif.match(q["sources_attendues"]), q["id"]
