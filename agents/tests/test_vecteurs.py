from aipm_agents.vecteurs import EncodeurFactice, similarite


def test_vecteurs_normalises_et_de_bonne_taille():
    (vecteur,) = EncodeurFactice().encoder_passages(["Risk identification"])
    assert len(vecteur) == 768
    assert abs(similarite(vecteur, vecteur) - 1) < 1e-9


def test_textes_proches_plus_similaires():
    encodeur = EncodeurFactice()
    question = encodeur.encoder_question("risk identification")
    proche, loin = encodeur.encoder_passages(["Risk identification list", "Project charter table"])
    assert similarite(question, proche) > similarite(question, loin)
