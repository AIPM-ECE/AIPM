"""Espace « Mon projet » : parcours des étapes et rapport d'avancement."""

from fastapi.testclient import TestClient

from aipm_backend.main import app

client = TestClient(app)


def test_parcours():
    r = client.get("/parcours")
    assert r.status_code == 200
    corps = r.json()
    assert "Boostcamp" in corps["regle_depot"]
    assert [e["id"] for e in corps["etapes"]][:2] == ["comprendre", "vision"]


def test_detail_etape():
    assert client.get("/parcours/suivi").json()["livrable"].startswith("Assignment 4")
    assert client.get("/parcours/nimporte").status_code == 404


def test_rapport_avancement():
    r = client.post("/outils/avancement", json={"pv": 100, "ev": 80, "ac": 100, "bac": 500})
    assert r.status_code == 200
    assert r.json()["spi"] == 0.8 and r.json()["delai"] == "en retard"
    assert client.post("/outils/avancement", json={"pv": 0, "ev": 1, "ac": 1}).status_code == 422
