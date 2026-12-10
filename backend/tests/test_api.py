import pytest
from fastapi.testclient import TestClient

from aipm_agents.llm import ModeleDemo, ModeleFactice
from aipm_agents.recherche import RechercheVide
from aipm_agents.schemas import Passage
from aipm_backend.depot import DepotMemoire
from aipm_backend.main import app, depot, modele_langage, recherche


class RechercheFixe:
    def chercher(self, question, projet_id, role, k=5):
        return [
            Passage(
                document="Syllabus PBP",
                section="Livrables",
                texte="Le Project Plan est rendu au jalon 2.",
                score=0.9,
                etiquette="Règle ECE",
                page=3,
            )
        ]


@pytest.fixture
def client():
    """Aucun accès à la base ni au modèle e5 : tout est remplacé par des doublures."""
    memoire = DepotMemoire()
    app.dependency_overrides.update(
        {depot: lambda: memoire, modele_langage: ModeleFactice, recherche: RechercheFixe}
    )
    # TestClient sans `with` : le démarrage de l'API (chargement du modèle e5, 1,1 Go)
    # n'est pas lancé, les tests restent rapides et la CI ne télécharge rien
    c = TestClient(app)
    c.memoire = memoire
    yield c
    app.dependency_overrides.clear()


def test_sante():
    assert TestClient(app).get("/health").json() == {"statut": "ok"}


def test_creer_et_lister_projets(client):
    assert client.post("/projects", json={"nom": "AIPM"}).status_code == 201
    assert client.get("/projects").json() == [{"id": 1, "nom": "AIPM", "phase": "cadrage"}]


def test_ask_projet_inconnu(client):
    assert client.post("/projects/42/ask", json={"question": "x"}).status_code == 404


def test_ask_repond_cite_et_enregistre(client):
    client.post("/projects", json={"nom": "AIPM"})
    reponse = client.post(
        "/projects/1/ask", json={"question": "Date du rendu ?", "role": "chef_de_projet"}
    ).json()
    assert reponse["refus"] is False and reponse["etiquette"] == "Règle ECE"
    assert reponse["citations"][0] == {
        "numero": 1,
        "document": "Syllabus PBP",
        "section": "Livrables",
        "page": 3,
    }
    projet_id, role, question, _ = client.memoire.messages[0]
    assert (projet_id, role, question) == (1, "chef_de_projet", "Date du rendu ?")


def test_ask_refuse_sans_passage(client):
    app.dependency_overrides[recherche] = RechercheVide
    client.post("/projects", json={"nom": "AIPM"})
    reponse = client.post("/projects/1/ask", json={"question": "Pâte à crêpes ?"}).json()
    assert reponse["refus"] is True and reponse["citations"] == []
    assert client.memoire.messages[0][3].refus  # le refus est enregistré aussi


def test_ask_refuse_un_role_inconnu(client):
    reponse = client.post("/projects/1/ask", json={"question": "x", "role": "pirate"})
    assert reponse.status_code == 422


def test_mode_demo_montre_les_passages():
    texte = ModeleDemo().generer(
        "", "Rôle : x.\n\nPassages autorisés :\n[1] Doc, p. 3\nTexte\n\nQuestion : ?"
    )
    assert texte.endswith("[1] Doc, p. 3\nTexte") and "démonstration" in texte
