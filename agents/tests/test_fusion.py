from aipm_agents.recherche import fusionner, quota_de_modeles, requete_mots_cles


def test_mots_cles_sans_mots_vides():
    assert requete_mots_cles("C'est quoi le SPI ?") == "spi"
    assert requete_mots_cles("Comment remplir le RACI du projet ?") == "raci"
    assert (
        requete_mots_cles("Comment remplir le RACI ?", seulement_sigles=False) == "remplir | raci"
    )
    assert requete_mots_cles("Identifier les risques ?") == ""


def test_rrf_fait_remonter_un_chunk_trouve_par_mots_cles():
    par_sens = [1, 2, 3, 4, 5]
    par_mots = [9, 1]  # le chunk 9 est absent de la recherche par le sens
    modele = dict.fromkeys([1, 2, 3, 4, 5, 9], False)
    retenus = fusionner([par_sens, par_mots], k=3, est_modele=modele, k_modeles=0)
    assert retenus[0] == 1  # présent dans les deux classements
    assert 9 in retenus


def test_quota_de_modeles():
    ordre = [1, 2, 3, 4, 5, 6, 7]
    modele = {1: True, 2: True, 3: True, 4: True, 5: False, 6: False, 7: False}
    retenus = fusionner([ordre], k=5, est_modele=modele, k_modeles=2)
    assert sorted(retenus) == [1, 2, 5, 6, 7]


def test_quota_complete_si_pas_assez_de_cours():
    modele = {1: True, 2: True, 3: True, 4: False}
    assert sorted(fusionner([[1, 2, 3, 4]], k=4, est_modele=modele, k_modeles=2)) == [1, 2, 3, 4]


def test_quota_selon_la_question():
    assert quota_de_modeles("Quel document remplir pour un changement ?", 2, 5) == 4
    assert quota_de_modeles("Où trouver le modèle de charte ?", 2, 5) == 4
    assert quota_de_modeles("Comment identifier les risques ?", 2, 5) == 2


def test_cours_avant_modeles_sauf_demande_de_document():
    modele = {1: True, 2: False}
    assert fusionner([[1], [2]], k=2, est_modele=modele, k_modeles=1) == [2, 1]
    assert fusionner([[1], [2]], k=2, est_modele=modele, k_modeles=1, modeles_dabord=True) == [1, 2]
