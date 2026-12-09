from fastapi.testclient import TestClient

from aipm_agents.llm import ModeleFactice
from aipm_agents.schemas import Passage
from aipm_backend.main import app, modele_langage, recherche


class RechercheFixe:
    def chercher(self, question, projet_id, role, k=5):
        return [
            Passage(
                document="Syllabus PBP",
                section="Livrables",
                texte="...",
                score=0.9,
                etiquette="Règle ECE",
            )
        ]


client = TestClient(app)


def teardown_function():
    app.dependency_overrides.clear()


def test_sante():
    assert client.get("/health").json() == {"statut": "ok"}


def test_ask_refuse_sans_index():
    app.dependency_overrides[modele_langage] = ModeleFactice
    reponse = client.post("/projects/p1/ask", json={"question": "Date du rendu ?"}).json()
    assert reponse["refus"] is True and reponse["citations"] == []


def test_ask_repond_avec_citations():
    app.dependency_overrides[modele_langage] = ModeleFactice
    app.dependency_overrides[recherche] = RechercheFixe
    reponse = client.post(
        "/projects/p1/ask", json={"question": "Date du rendu ?", "role": "chef_de_projet"}
    ).json()
    assert reponse["refus"] is False
    assert reponse["etiquette"] == "Règle ECE"
    assert reponse["citations"][0]["document"] == "Syllabus PBP"


def test_ask_refuse_un_role_inconnu():
    reponse = client.post("/projects/p1/ask", json={"question": "x", "role": "pirate"})
    assert reponse.status_code == 422
