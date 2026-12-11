import os

import httpx
import pytest

API_URL = os.environ.get("API_URL")


def pytest_collection_modifyitems(config, items):
    if API_URL:
        return
    passer = pytest.mark.skip(reason="API_URL non défini : tests de services ignorés")
    for item in items:
        item.add_marker(passer)


@pytest.fixture(scope="session")
def api() -> httpx.Client:
    with httpx.Client(base_url=API_URL or "http://invalid", timeout=10.0) as client:
        yield client


@pytest.fixture(scope="session")
def projet(api) -> int:
    """Un espace projet créé pour la session : /projects/{projet_id}/ask exige un projet existant."""
    reponse = api.post("/projects", json={"nom": "Tests de services"})
    assert reponse.status_code == 201, reponse.text
    return reponse.json()["id"]
