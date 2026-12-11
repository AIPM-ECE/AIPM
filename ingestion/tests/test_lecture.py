"""Chaque lecteur est testé sur un petit fichier fabriqué ici : pas besoin des vraies sources."""

import pymupdf
import pytest
from docx import Document as DocumentWord
from openpyxl import Workbook

from aipm_ingestion.lecture import lire, nettoyer


def test_nettoyer():
    assert nettoyer("  a   b \n\n\n  c ") == "a b\nc"


def test_pdf_une_page_un_bloc(tmp_path):
    chemin = tmp_path / "cours.pdf"
    pdf = pymupdf.open()
    for titre in ("Risk Management", "Quality"):
        pdf.new_page().insert_text((72, 72), f"10/11/2026\n3\n{titre}\nUn texte sur {titre}.")
    pdf.save(chemin)

    blocs = lire(chemin)
    # la date et le numéro en tête de diapositive sont écartés
    assert [(b.section, b.page) for b in blocs] == [("Risk Management", 1), ("Quality", 2)]
    assert "10/11/2026" not in blocs[0].texte


def test_docx_titres_et_tableaux(tmp_path):
    chemin = tmp_path / "modele.docx"
    doc = DocumentWord()
    doc.add_paragraph("Introduction du modèle.")
    doc.add_heading("Scope", level=1)
    doc.add_paragraph("Ce qui est inclus.")
    tableau = doc.add_table(rows=2, cols=2)
    tableau.cell(0, 0).text, tableau.cell(0, 1).text = "Livrable", "Date"
    tableau.cell(1, 0).text, tableau.cell(1, 1).text = "Charte", "15/10"
    doc.save(chemin)

    blocs = lire(chemin)
    assert blocs[0].section == "" and "Introduction" in blocs[0].texte
    assert blocs[1].section == "Scope"
    assert "Livrable | Date\nCharte | 15/10" in blocs[1].texte


def test_xlsx_une_feuille_un_bloc(tmp_path):
    chemin = tmp_path / "workbook.xlsx"
    classeur = Workbook()
    feuille = classeur.active
    feuille.title = "Risks"
    feuille.append(["Risque", None, "Probabilité"])
    feuille.append([None, None, None])
    feuille.append(["Retard", None, 0.3])
    feuille.append([2])  # numéro d'une ligne vide du modèle : écarté
    feuille.append([3, 43637])
    classeur.save(chemin)

    assert lire(chemin)[0].section == "Risks"
    assert lire(chemin)[0].texte == "Risque | Probabilité\nRetard | 0.3"


def test_format_inconnu(tmp_path):
    with pytest.raises(ValueError):
        lire(tmp_path / "ancien.doc")


def test_docx_titres_sans_contenu_gardes(tmp_path):
    chemin = tmp_path / "formulaire.docx"
    doc = DocumentWord()
    for titre in ("Story:", "Steps:"):
        doc.add_heading(titre, level=2)
    doc.save(chemin)
    assert [b.texte for b in lire(chemin)] == ["Story:", "Steps:"]


def test_lignes_repetees_retirees():
    from aipm_ingestion.lecture import Bloc, retirer_repetitions

    entete = "Project | Project title here | Project # here"
    blocs = [Bloc(f"{entete}\nRisk {i} | Owner", f"Feuille {i}") for i in range(3)]
    blocs.append(Bloc(entete, "Vide"))
    nettoyes = retirer_repetitions(blocs)
    assert [b.texte for b in nettoyes] == ["Risk 0 | Owner", "Risk 1 | Owner", "Risk 2 | Owner"]


def test_txt_decoupe_par_titres(tmp_path):
    chemin = tmp_path / "consignes.txt"
    chemin.write_text(
        "### Assignment 1: Vision\nRendre le PDF.\n### Assignment 2.1: Charter\nDate."
    )
    blocs = lire(chemin)
    assert [(b.section, b.texte) for b in blocs] == [
        ("Assignment 1: Vision", "Rendre le PDF."),
        ("Assignment 2.1: Charter", "Date."),
    ]


def test_information_repetee_dans_quelques_sections_gardee():
    from aipm_ingestion.lecture import Bloc, retirer_repetitions

    regle = "Filename convention = M1PBP26_<GroupID>_<DocumentName>_<Version>"
    blocs = [Bloc(f"{regle}\nDevoir {i}") for i in range(3)]
    blocs += [Bloc(f"Devoir {i}") for i in range(3, 6)]
    assert all(regle in b.texte for b in retirer_repetitions(blocs)[:3])
