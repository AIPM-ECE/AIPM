"""Seuil de confiance et glossaire ECE (AIPM-ECE), documents du projet (PMA_Project)."""

import io

import pytest
from aipm import documents, fiabilite
from aipm.retriever import Hit


def hit(texte, titre="fiche"):
    return Hit({"titre": titre, "texte": texte, "source": "x/y", "type": "ecole", "liens": []}, 5.0)


def test_glossaire_reconnait_sigles_et_variantes():
    assert [
        g["terme"] for g in fiabilite.termes_dans("c'est quoi un RACI et une project charter ?")
    ] == ["RACI", "Charte de projet"]
    assert fiabilite.termes_dans("je mange une pomme") == []
    assert "Modèle de l'école : RAM_Template" in fiabilite.definitions_pour_modele(
        fiabilite.termes_dans("raci")
    )


def test_confiance_couverture_ponderee():
    idf = {"budget": 2.0, "prototyp": 3.0, "banan": 1.0}
    assert fiabilite.confiance("budget du prototype", [hit("Le budget d'un prototype")], idf) == 1.0
    assert fiabilite.confiance("budget du prototype", [hit("Le budget")], idf) == 0.4
    # un mot absent de toute la base pèse le maximum
    assert (
        fiabilite.confiance("calories banane photosynthèse", [hit("banane")], idf) < fiabilite.SEUIL
    )
    assert fiabilite.confiance("", [], idf) == 0.0


def test_mots_generaux_ignores():
    # « trouver mes premiers clients » : seuls les mots du sujet comptent (refusé à 28 % avant)
    idf = {"trouver": 4.9, "premier": 4.0, "client": 3.4}
    assert (
        fiabilite.confiance(
            "Comment trouver mes premiers clients ?", [hit("Qui sont tes clients ?")], idf
        )
        == 1.0
    )
    # une question faite seulement de mots généraux reste mesurée sur ces mots
    assert fiabilite.confiance("trouver le premier", [hit("rien à voir")], idf) == 0.0


def test_meme_racine_couverte():
    idf = {"organisation": 3.0, "equipe": 2.7}
    # « organiser » n'est dans aucune fiche, « organisation » si
    assert (
        fiabilite.confiance(
            "Comment organiser mon équipe ?", [hit("L'organisation de l'équipe")], idf
        )
        == 1.0
    )
    assert fiabilite.confiance("calories banane", [hit("Le budget de l'équipe")], idf) == 0.0


def test_glossaire_compte_comme_couvert():
    q = "c'est quoi un RACI"
    assert fiabilite.confiance(q, [], {"raci": 3.0}, fiabilite.termes_dans(q)) == 1.0


def test_document_word_et_recherche():
    from docx import Document

    d = Document()
    d.add_heading("Cahier des charges GreenBox", 1)
    d.add_paragraph(
        "Le capteur d'humidité mesure le sol toutes les heures et envoie une alerte sur le téléphone. "
        * 3
    )
    t = d.add_table(rows=1, cols=2)
    t.rows[0].cells[0].text, t.rows[0].cells[1].text = "Batterie", "Autonomie de six mois"
    b = io.BytesIO()
    d.save(b)
    doc = documents.lire("cdc.docx", b.getvalue())
    assert doc["format"] == "Word" and "## Cahier des charges" in doc["blocs"][0]["texte"]
    mem = {"documents": []}
    documents.ajouter(mem, doc)
    hits = documents.chercher(mem, "Quelle autonomie pour la batterie ?")
    assert hits and hits[0].chunk["type"] == "projet" and "cdc.docx" in hits[0].chunk["titre"]
    assert documents.chercher(mem, "recette de crêpes") == []


def test_powerpoint_avec_notes():
    from pptx import Presentation
    from pptx.util import Inches

    pr = Presentation()
    s = pr.slides.add_slide(pr.slide_layouts[1])
    s.shapes.title.text = "Pitch GreenBox pour le jury"
    s.notes_slide.notes_text_frame.text = (
        "Insister sur le prix de vente de 39 euros et la cible des étudiants en colocation."
    )
    s.shapes.add_table(1, 2, Inches(1), Inches(3), Inches(4), Inches(1)).table.cell(
        0, 0
    ).text = "Concurrent Parrot"
    b = io.BytesIO()
    pr.save(b)
    doc = documents.lire("pitch.pptx", b.getvalue())
    texte = doc["blocs"][0]["texte"]
    assert doc["pages"] == 1 and "39 euros" in texte and "Concurrent Parrot" in texte


def test_refus_formats_et_limites():
    with pytest.raises(documents.DocumentIllisible):
        documents.lire("virus.exe", b"MZ")
    with pytest.raises(documents.DocumentIllisible):
        documents.lire("vide.txt", b"   ")
    with pytest.raises(documents.DocumentIllisible):
        documents.lire("faux.pdf", b"pas un pdf")
    mem = {"documents": [{"nom": f"d{i}", "blocs": []} for i in range(documents.MAX_DOCUMENTS)]}
    with pytest.raises(documents.DocumentIllisible):
        documents.ajouter(mem, {"nom": "en_trop", "blocs": []})
    documents.ajouter(mem, {"nom": "d0", "blocs": [1]})  # même nom : remplacé, pas ajouté
    assert len(mem["documents"]) == documents.MAX_DOCUMENTS


def test_decoupage_chevauchement():
    blocs = documents.decouper("\n\n".join(f"Paragraphe numéro {i} " * 20 for i in range(10)))
    assert len(blocs) > 2 and all(
        len(b) <= documents.BLOC + documents.CHEVAUCHEMENT + 450 for b in blocs
    )
