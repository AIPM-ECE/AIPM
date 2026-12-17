from aipm_agents.llm import ModeleFactice
from aipm_agents.reponse import MESSAGE_INDISPONIBLE, MESSAGE_REFUS, reference, repondre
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
    # le modèle ne cite que [1] : seule cette source est listée
    assert [c.numero for c in reponse.citations] == [1]
    systeme, utilisateur = llm.dernier_appel
    assert "seulement avec les passages" in systeme
    # sous le seuil mais choisi par la recherche : envoyé au modèle
    assert "[3] GPM1 Module 3" in utilisateur
    assert "le chef de projet" in utilisateur


def passages_abc():
    return [passage(0.9).model_copy(update={"document": d}) for d in ("A", "B", "C")]


def test_citations_renumerotees_dans_l_ordre():
    llm = ModeleFactice("Le WBS découpe le travail [3]. Il sert au planning [1][3]. Faux [7].")
    reponse = repondre("WBS ?", "membre", passages_abc(), llm, seuil=0.5)
    assert reponse.texte == "Le WBS découpe le travail [1]. Il sert au planning [2][1]. Faux ."
    assert [(c.numero, c.document) for c in reponse.citations] == [(1, "C"), (2, "A")]


def test_sans_numero_toutes_les_sources_restent():
    reponse = repondre("WBS ?", "membre", passages_abc(), ModeleFactice("Texte."), seuil=0.5)
    assert len(reponse.citations) == 3


def test_le_modele_peut_dire_hors_sources():
    reponse = repondre("WBS ?", "membre", passages_abc(), ModeleFactice("HORS_SOURCES"), 0.5)
    assert reponse.refus and reponse.texte == MESSAGE_REFUS and reponse.citations == []


def test_modele_indisponible_message_clair():
    class EnPanne:
        def generer(self, systeme, utilisateur):
            raise TimeoutError("délai dépassé")

    reponse = repondre("WBS ?", "membre", passages_abc(), EnPanne(), seuil=0.5)
    assert reponse.refus and reponse.texte == MESSAGE_INDISPONIBLE


def test_reference_avec_page():
    p = Passage(
        document="PMF Module 5", section="Risk identification", texte="...", score=0.9, page=5
    )
    assert reference(p) == "PMF Module 5, Risk identification, p. 5"
    assert reference(p.model_copy(update={"section": "", "page": None})) == "PMF Module 5"
