from aipm_ingestion.catalogue import Document
from aipm_ingestion.indexer import MIN_MOTS, TAILLE, avec_contexte, preparer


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
