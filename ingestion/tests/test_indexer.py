from aipm_ingestion.catalogue import Document
from aipm_ingestion.indexer import TAILLE, preparer


def document(tmp_path, nom, texte):
    chemin = tmp_path / nom
    chemin.write_text(texte, encoding="utf-8")
    return Document("S99", nom, chemin, "Règle ECE")


def test_empreinte_du_texte_et_non_du_fichier(tmp_path):
    a = document(tmp_path, "a.txt", "Le   WBS découpe le projet.\n\n")
    b = document(tmp_path, "b.txt", "Le WBS découpe le projet.")
    assert preparer(a)[0] == preparer(b)[0]  # même texte une fois nettoyé : doublon repéré


def test_passages_assez_courts_pour_le_modele(tmp_path):
    long = document(tmp_path, "long.txt", " ".join(f"mot{i}" for i in range(1000)))
    _, passages = preparer(long)
    assert len(passages) > 1
    assert all(len(texte.split()) <= TAILLE for _, _, texte in passages)
