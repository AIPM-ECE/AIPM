from docx import Document as DocumentWord

from aipm_ingestion.catalogue import Document
from aipm_ingestion.indexer import (
    MIN_MOTS,
    SECTION_CARTE,
    TAILLE,
    avec_contexte,
    preparer,
    rubriques,
)
from aipm_ingestion.lecture import Bloc


def document(tmp_path, nom, texte, categorie="cours"):
    chemin = tmp_path / nom
    chemin.write_text(texte, encoding="utf-8")
    return Document("S99", nom, chemin, "Règle ECE", categorie)


def test_empreinte_du_texte_et_non_du_fichier(tmp_path):
    a = document(tmp_path, "a.txt", "Le   WBS découpe le projet.\n\n")
    b = document(tmp_path, "b.txt", "Le WBS découpe le projet.")
    assert preparer(a)[0] == preparer(b)[0]  # même texte une fois nettoyé : doublon repéré


def test_passages_assez_courts_pour_le_modele(tmp_path):
    long = document(tmp_path, "long.txt", " ".join(f"mot{i}" for i in range(1000)))
    _, passages = preparer(long)
    assert len(passages) > 1
    assert all(len(texte.split()) <= TAILLE for _, _, texte in passages)


def test_chunks_trop_petits_ecartes(tmp_path):
    vide = document(tmp_path, "formulaire.txt", "Story: Preconditions and inputs: Steps:")
    assert preparer(vide)[1] == []
    plein = document(tmp_path, "cours.txt", " ".join(["risk"] * MIN_MOTS))
    assert len(preparer(plein)[1]) == 1


def test_contexte_ajoute_avant_le_vecteur(tmp_path):
    doc = document(tmp_path, "Modèle PBP : Change Management Plan", "x")
    texte = avec_contexte(doc, "Change Review Board", "Role | Name Change manager")
    assert texte == (
        "Modèle PBP : Change Management Plan : Change Review Board\nRole | Name Change manager"
    )
    assert avec_contexte(doc, "", "abc") == "Modèle PBP : Change Management Plan\nabc"


def test_carte_du_modele(tmp_path):
    chemin = tmp_path / "Change Log.docx"
    doc = DocumentWord()
    doc.add_heading("Change Log", level=1)
    tableau = doc.add_table(rows=1, cols=3)
    for i, nom in enumerate(("ID", "Description", "Status")):
        tableau.cell(0, i).text = nom
    doc.save(chemin)
    modele = Document("S13", "Modèle PBP : Change Log", chemin, "Règle ECE", "modele")

    _, passages = preparer(modele)
    section, page, carte = passages[0]  # la carte passe même si le modèle est presque vide
    assert section == SECTION_CARTE and page is None
    assert "Modèle PBP : Change Log" in carte
    assert "Rubriques : Change Log ; ID ; Description ; Status." in carte


def test_rubriques_des_modeles_en_tableaux():
    blocs = [
        Bloc("Scope | In Scope: | How flexible?\nSponsor: | 12 | Une phrase bien trop longue ici")
    ]
    assert rubriques(blocs) == ["Scope", "In Scope", "Sponsor"]


def test_doublons_reperes_malgre_la_carte(tmp_path):
    texte = " ".join(["scope"] * MIN_MOTS)
    gpm1 = document(tmp_path, "Modèle GPM1 : Charter.txt", texte, "modele")
    pbp = document(tmp_path, "Modèle PBP : Charter.txt", texte, "modele")
    assert preparer(gpm1)[0] == preparer(pbp)[0]


def test_pas_de_carte_pour_un_cours(tmp_path):
    cours = document(tmp_path, "cours.txt", " ".join(["risk"] * MIN_MOTS))
    assert all(section != SECTION_CARTE for section, _, _ in preparer(cours)[1])


def test_deux_modeles_presque_vides_ne_sont_pas_des_doublons(tmp_path):
    a = document(tmp_path, "Executive Summary.txt", "Executive Summary Proposal name:", "modele")
    b = document(tmp_path, "Use Case Worksheet.txt", "Story: Steps: Post-conditions:", "modele")
    assert preparer(a)[0] != preparer(b)[0]
