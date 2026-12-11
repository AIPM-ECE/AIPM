"""Le jeu de 60 questions (eval/questions/questions.csv) rejoué contre l'API démarrée.

Ces tests ne vérifient que ce qui doit être vrai pour toute version : le contrat de réponse,
le refus des 10 questions hors périmètre et le temps de réponse. La qualité des réponses
(sources, étiquettes, exactitude) se mesure avec eval/evaluer.py.
"""

import csv
import statistics
import time
from pathlib import Path

import pytest

QUESTIONS = Path(__file__).resolve().parents[2] / "eval" / "questions" / "questions.csv"

with QUESTIONS.open(encoding="utf-8", newline="") as fichier:
    JEU = list(csv.DictReader(fichier))
HORS_PERIMETRE = [q for q in JEU if q["doit_refuser"] == "oui"]
CHAMPS = {"texte", "citations", "confiance", "etiquette", "refus"}


@pytest.fixture(scope="module")
def reponses(api, projet):
    resultats = {}
    for question in JEU:
        debut = time.perf_counter()
        r = api.post(
            f"/projects/{projet}/ask",
            json={"question": question["question"], "role": question["role"]},
        )
        resultats[question["id"]] = (r, time.perf_counter() - debut)
    return resultats


@pytest.mark.parametrize("question", JEU, ids=[q["id"] for q in JEU])
def test_contrat_de_reponse(reponses, question):
    reponse, _ = reponses[question["id"]]
    assert reponse.status_code == 200
    corps = reponse.json()
    assert set(corps) >= CHAMPS
    assert 0 <= corps["confiance"] <= 1
    if corps["refus"]:
        assert corps["etiquette"] is None
    else:
        assert corps["citations"], "une réponse non refusée doit citer au moins une source"
        assert corps["etiquette"] in {"Règle ECE", "Bonne pratique générale"}


@pytest.mark.parametrize("question", HORS_PERIMETRE, ids=[q["id"] for q in HORS_PERIMETRE])
def test_questions_hors_perimetre_refusees(reponses, question):
    corps = reponses[question["id"]][0].json()
    assert corps["refus"] is True, question["question"]


def test_temps_de_reponse_median_sous_4_secondes(reponses):
    assert statistics.median(duree for _, duree in reponses.values()) < 4.0
