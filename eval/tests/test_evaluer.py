"""Notation automatique et indicateurs, sans API (réponses simulées)."""

from evaluer import indicateurs, normaliser, noter

QUESTION = {
    "id": "Q03",
    "question": "C'est quoi le chemin critique ?",
    "role": "membre",
    "theme": "planification",
    "etiquette_attendue": "Bonne pratique générale",
    "reponse_reference": "...",
    "sources_attendues": "Syllabus GPM_1 v1.0 > Module 5",
    "doit_refuser": "non",
}
HORS = {
    **QUESTION,
    "id": "Q51",
    "theme": "hors périmètre",
    "etiquette_attendue": "",
    "sources_attendues": "",
    "doit_refuser": "oui",
}


def reponse(refus=False, document="Syllabus GPM_1 v1.0", etiquette="Bonne pratique générale"):
    citations = (
        []
        if refus or document is None
        else [{"numero": 1, "document": document, "section": "Module 5"}]
    )
    return {
        "texte": "…",
        "citations": citations,
        "confiance": 0.8,
        "etiquette": None if refus else etiquette,
        "refus": refus,
    }


def test_normaliser_ignore_accents_casse_et_espaces():
    assert normaliser("  Règle  ÉCE ") == "regle ece"


def test_bonne_reponse_sourcee():
    note = noter(QUESTION, reponse(), 1.2)
    assert note["refus_correct"] and note["source_correcte"] and note["etiquette_correcte"]
    assert not note["sans_source"]


def test_mauvaise_source_et_mauvaise_etiquette():
    note = noter(QUESTION, reponse(document="Autre cours", etiquette="Règle ECE"), 1.0)
    assert note["source_correcte"] is False
    assert note["etiquette_correcte"] is False


def test_reponse_sans_citation_compte_comme_sans_source():
    assert noter(QUESTION, reponse(document=None), 1.0)["sans_source"] is True


def test_refus_attendu_et_obtenu():
    note = noter(HORS, reponse(refus=True), 0.3)
    assert note["refus_correct"] and note["source_correcte"] is None


def test_refus_a_tort():
    note = noter(QUESTION, reponse(refus=True), 0.3)
    assert note["refus_correct"] is False and not note["sans_source"]


def test_indicateurs():
    notes = [
        noter(QUESTION, reponse(), 1.0),
        noter(QUESTION, reponse(document=None), 3.0),
        noter(QUESTION, reponse(refus=True), 2.0),
        noter(HORS, reponse(refus=True), 0.5),
        noter(HORS, reponse(), 0.5),
    ]
    resume = indicateurs(notes)
    assert resume["questions"] == 5
    assert resume["refus_corrects_hors_perimetre"] == 0.5
    assert resume["refus_a_tort"] == round(1 / 3, 3)
    assert resume["sources_correctes"] == 0.5
    assert resume["reponses_sans_source"] == 0.2
    assert resume["temps_median_s"] == 1.0
    assert resume["objectifs"]["atteints"] is False


def test_une_version_qui_refuse_tout_n_atteint_pas_les_objectifs():
    notes = [noter(QUESTION, reponse(refus=True), 0.1), noter(HORS, reponse(refus=True), 0.1)]
    assert indicateurs(notes)["objectifs"]["atteints"] is False


def test_objectifs_atteints():
    notes = [noter(QUESTION, reponse(), 1.0), noter(HORS, reponse(refus=True), 0.5)]
    assert indicateurs(notes)["objectifs"]["atteints"] is True


def test_erreur_notee_sans_compter_comme_sans_source():
    note = noter(QUESTION, {"texte": "ERREUR : HTTPStatusError", "erreur": True}, 7.0)
    assert note["erreur"] and not note["sans_source"] and note["source_correcte"] is None
    resume = indicateurs([note, noter(HORS, reponse(refus=True), 0.5)])
    assert resume["erreurs"] == 0.5 and resume["objectifs"]["atteints"] is False


def test_citations_vraiment_utilisees():
    r = reponse() | {"texte": "Le SPI vaut EV / PV [1]. Voir aussi [1]."}
    r["citations"] = r["citations"] * 3
    note = noter(QUESTION, r, 1.0)
    assert (note["citations_listees"], note["citations_dans_texte"]) == (3, 1)
