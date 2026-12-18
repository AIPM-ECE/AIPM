"""Langue de l'interface (aipm/langue.py) : traduction des textes et questions en anglais."""

import json

import pytest
from aipm import langue


@pytest.fixture(autouse=True)
def anglais():
    langue.choisir("en")
    yield
    langue.choisir("fr")


def test_francais_inchange():
    langue.choisir("fr")
    assert langue.traduire("Se connecter") == "Se connecter"
    assert langue.vers_francais("How much does it cost?") == "How much does it cost?"
    assert langue.consigne("Réponds uniquement en français.") == "Réponds uniquement en français."


def test_texte_exact_et_modele():
    assert langue.traduire("Se connecter") == "Sign in"
    assert langue.traduire("Diagramme de Gantt : GreenBox") == "Gantt chart: GreenBox"
    # les parties variables connues sont traduites aussi
    assert langue.traduire("Cadrage · fait") == "Scoping · done"


def test_modele_precis_avant_general():
    texte = "Cadrage. Désactivée : le bureau ne la fait plus et elle sort du plan."
    assert (
        langue.traduire(texte)
        == "Scoping. Disabled: the office no longer does it and it leaves the plan."
    )


def test_html_garde_ses_balises():
    assert (
        langue.traduire('<div class="aipm-etape">Étape 2 sur 3</div>')
        == '<div class="aipm-etape">Step 2 of 3</div>'
    )
    p = '<p class="aipm-muted">Les agents répondent pour <b>GreenBox</b>. Tu peux enchaîner : « et pour le budget ? »</p>'
    assert langue.traduire(p).startswith(
        '<p class="aipm-muted">The agents answer for <b>GreenBox</b>.'
    )
    style = "<style>.x {color:red}</style>"
    assert langue.traduire(style) == style


def test_phrases_connues_une_a_une():
    alerte = (
        "Chiffres indicatifs : à faire valider par un expert-comptable. "
        "15 montants sans source retirés : demande des devis pour les chiffrer."
    )
    assert langue.traduire(alerte) == (
        "Indicative figures: have them checked by a chartered accountant. "
        "15 unsourced amounts removed: ask for quotes to price them."
    )


def test_texte_inconnu_reste_tel_quel():
    assert (
        langue.traduire("Une phrase que personne n'a traduite.")
        == "Une phrase que personne n'a traduite."
    )
    assert langue.traduire(None) is None


def test_dictionnaire_valide():
    d = json.loads((langue.DOSSIER / "en.json").read_text(encoding="utf-8"))
    for fr, en in d["modeles"].items():
        assert fr.count("{}") == en.count("{}"), fr


@pytest.mark.parametrize(
    "question, attendus",
    [
        ("Which legal form should I choose if I am on my own?", {"statut", "juridique", "seul"}),
        ("How do I find my first customers?", {"trouver", "clients"}),
        ("Is a car-sharing app feasible for 4 students in 3 months?", {"faisable", "4", "mois"}),
        ("Make me a schedule for 20/03/2027", {"rétroplanning", "20/03/2027"}),
    ],
)
def test_question_anglaise_en_mots_francais(question, attendus):
    assert attendus <= set(langue.vers_francais(question).split())


def test_nom_de_projet_retire_hors_sujet_garde():
    assert "greenbox" not in langue.vers_francais("What risks could make GreenBox fail?")
    # une question hors sujet garde ses mots inconnus : la confiance restera basse
    assert "calories" in langue.vers_francais("How many calories in a banana?")


def test_consigne_en_anglais():
    c = langue.consigne("Tu réponds en français. Réponds uniquement en français.")
    assert "français" not in c and "English" in c
