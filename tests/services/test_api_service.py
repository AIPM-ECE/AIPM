"""Tests de services : l'image de l'API, démarrée avec ses vraies dépendances (db, stockage,
secrets rendus en RAM), respecte le contrat docs/CONTRAT_API.md."""

import os
import time

import pytest

ROLES = ["membre", "chef_de_projet", "tuteur", "admin"]


def test_sante(api):
    reponse = api.get("/health")
    assert reponse.status_code == 200
    assert reponse.json() == {"statut": "ok"}


def test_documentation_openapi_exposee(api):
    schema = api.get("/openapi.json").json()
    assert schema["info"]["title"] == "AIPM"
    assert "/projects/{projet_id}/ask" in schema["paths"]


def test_ask_refuse_sans_index_et_respecte_le_contrat(api):
    corps = api.post("/projects/demo/ask", json={"question": "Que rendre au jalon 2 ?"}).json()
    assert set(corps) >= {"texte", "citations", "confiance", "etiquette", "refus"}
    assert corps["refus"] is True
    assert corps["etiquette"] is None
    assert corps["citations"] == []


def test_ask_accepte_tous_les_roles(api):
    for role in ROLES:
        r = api.post("/projects/demo/ask", json={"question": "Bonjour", "role": role})
        assert r.status_code == 200, role


def test_ask_rejette_les_entrees_invalides(api):
    assert (
        api.post("/projects/demo/ask", json={"question": "x", "role": "pirate"}).status_code == 422
    )
    assert api.post("/projects/demo/ask", json={"question": ""}).status_code == 422
    assert api.post("/projects/demo/ask", json={"question": "a" * 2001}).status_code == 422


def test_pas_d_entete_serveur_qui_trahit_la_pile(api):
    entetes = {k.lower() for k in api.get("/health").headers}
    assert "server" not in entetes


@pytest.mark.skipif(
    not os.environ.get("API_URL", "").startswith("https://"),
    reason="en-têtes ajoutés par Traefik : vérifiés sur le site déployé",
)
def test_entetes_de_securite(api):
    entetes = api.get("/health").headers
    assert entetes["x-content-type-options"] == "nosniff"
    assert entetes["x-frame-options"] == "DENY"
    assert "max-age=" in entetes["strict-transport-security"]


def test_temps_de_reponse_sante(api):
    debut = time.perf_counter()
    for _ in range(20):
        api.get("/health")
    assert (time.perf_counter() - debut) / 20 < 0.2
