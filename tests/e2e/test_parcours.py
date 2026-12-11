"""Parcours navigateur (Selenium). Aujourd'hui sur la documentation interactive de l'API ;
le parcours « poser une question dans un projet » s'active dès que FRONTEND_URL est fourni."""

import json
import os

import pytest
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as ec
from selenium.webdriver.support.ui import WebDriverWait

API_URL = os.environ.get("API_URL")  # URL vue depuis le navigateur (réseau Docker)
FRONTEND_URL = os.environ.get("FRONTEND_URL")


@pytest.mark.skipif(not API_URL, reason="API_URL non défini")
def test_swagger_ui_affiche_la_route_ask(navigateur):
    navigateur.get(f"{API_URL}/docs")
    WebDriverWait(navigateur, 20).until(ec.title_contains("AIPM"))
    WebDriverWait(navigateur, 20).until(
        ec.presence_of_element_located((By.CSS_SELECTOR, ".opblock-summary-path"))
    )
    chemins = [e.text for e in navigateur.find_elements(By.CSS_SELECTOR, ".opblock-summary-path")]
    assert any("/projects/{projet_id}/ask" in c.replace("\u200b", "") for c in chemins)


@pytest.mark.skipif(not API_URL, reason="API_URL non défini")
def test_le_navigateur_recoit_un_refus_poli_sans_index(navigateur):
    navigateur.get(f"{API_URL}/health")
    reponse = navigateur.execute_async_script(
        """
        const fin = arguments[arguments.length - 1];
        const poster = (url, corps) => fetch(url, {method: 'POST',
              headers: {'Content-Type': 'application/json'}, body: JSON.stringify(corps)})
          .then(r => r.json());
        poster('/projects', {nom: 'Parcours navigateur'})
          .then(p => poster(`/projects/${p.id}/ask`, {question: 'Quelle est la date du jalon 2 ?'}))
          .then(j => fin(JSON.stringify(j))).catch(e => fin('ERREUR ' + e));
        """
    )
    corps = json.loads(reponse)
    assert corps["refus"] is True
    assert "tuteur" in corps["texte"]


@pytest.mark.skipif(not FRONTEND_URL, reason="interface Next.js pas encore déployée")
def test_page_accueil_frontend(navigateur):
    navigateur.get(FRONTEND_URL)
    WebDriverWait(navigateur, 20).until(
        lambda d: d.execute_script("return document.readyState") == "complete"
    )
    assert "AIPM" in navigateur.title
