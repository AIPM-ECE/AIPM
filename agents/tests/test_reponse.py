from aipm_agents.llm import ModeleFactice
from aipm_agents.reponse import MESSAGE_REFUS, reference, repondre
from aipm_agents.schemas import Passage


def passage(score: float, etiquette: str = "Bonne pratique générale") -> Passage:
    return Passage(
        document="GPM1 Module 3",
        section="Planification",
        texte="Le WBS découpe...",
        score=score,
        etiquette=etiquette,
    )


def test_refus_sans_passage():
    llm = ModeleFactice()
    reponse = repondre("Qu'est-ce qu'un WBS ?", "membre", [], llm, seuil=0.5)
    assert reponse.refus and reponse.texte == MESSAGE_REFUS
    assert llm.dernier_appel is None


def test_refus_sous_le_seuil():
    reponse = repondre("Météo ?", "membre", [passage(0.2)], ModeleFactice(), seuil=0.5)
    assert reponse.refus


def test_reponse_citee_et_etiquetee():
    llm = ModeleFactice()
    passages = [passage(0.8, "Règle ECE"), passage(0.6), passage(0.3)]
    reponse = repondre("Qu'est-ce qu'un WBS ?", "chef_de_projet", passages, llm, seuil=0.5)

    assert not reponse.refus
    assert reponse.etiquette == "Règle ECE"
    # sous le seuil mais choisi par la recherche : gardé
    assert [c.numero for c in reponse.citations] == [1, 2, 3]
    systeme, utilisateur = llm.dernier_appel
    assert "uniquement à partir des passages" in systeme
    assert "[3] GPM1 Module 3" in utilisateur
    assert "le chef de projet" in utilisateur


def test_reference_avec_page():
    p = Passage(
        document="PMF Module 5", section="Risk identification", texte="...", score=0.9, page=5
    )
    assert reference(p) == "PMF Module 5, Risk identification, p. 5"
    assert reference(p.model_copy(update={"section": "", "page": None})) == "PMF Module 5"
