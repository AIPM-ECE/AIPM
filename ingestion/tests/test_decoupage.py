import pytest

from aipm_ingestion.decoupage import decouper


def test_texte_court_un_seul_passage():
    assert decouper("un deux trois", taille=10, chevauchement=2) == ["un deux trois"]


def test_texte_vide():
    assert decouper("") == []


def test_chevauchement():
    mots = " ".join(str(i) for i in range(10))
    passages = decouper(mots, taille=4, chevauchement=1)
    assert passages == ["0 1 2 3", "3 4 5 6", "6 7 8 9"]


def test_parametres_invalides():
    with pytest.raises(ValueError):
        decouper("a b", taille=5, chevauchement=5)
