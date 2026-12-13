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


# ---------- Connexion et back office (interface branchée sur l'API) ----------
# Compte admin fourni par l'environnement, jamais écrit dans le dépôt :
#   E2E_ADMIN_EMAIL / E2E_ADMIN_MOT_DE_PASSE (le même que ADMIN_EMAIL / ADMIN_MOT_DE_PASSE de l'API)
ADMIN_EMAIL = os.environ.get("E2E_ADMIN_EMAIL")
ADMIN_MDP = os.environ.get("E2E_ADMIN_MOT_DE_PASSE")
avec_compte = pytest.mark.skipif(
    not (FRONTEND_URL and ADMIN_EMAIL and ADMIN_MDP), reason="interface ou compte admin E2E absents"
)


def _attendre(navigateur, condition, delai=20):
    return WebDriverWait(navigateur, delai).until(condition)


def _se_connecter(navigateur, email, mot_de_passe):
    navigateur.delete_all_cookies()
    navigateur.get(f"{FRONTEND_URL}/login")
    navigateur.execute_script("localStorage.clear(); sessionStorage.clear();")
    navigateur.get(f"{FRONTEND_URL}/login")
    _sans_loader(navigateur)
    champ = _attendre(
        navigateur, ec.element_to_be_clickable((By.CSS_SELECTOR, "input[type=email]"))
    )
    champ.send_keys(email)
    navigateur.find_element(By.CSS_SELECTOR, "input[type=password]").send_keys(mot_de_passe)
    navigateur.find_element(By.CSS_SELECTOR, "button[type=submit]").click()


def _sans_loader(navigateur):
    """Attend la fin de l'écran de chargement (il couvre la page pendant ~1 s)."""
    _attendre(
        navigateur, ec.invisibility_of_element_located((By.CSS_SELECTOR, ".loader:not(.burst)"))
    )


def _bouton(navigateur, texte):
    _sans_loader(navigateur)
    return _attendre(
        navigateur, ec.element_to_be_clickable((By.XPATH, f"//button[normalize-space()='{texte}']"))
    )


@avec_compte
def test_mauvais_mot_de_passe_affiche_une_erreur(navigateur):
    _se_connecter(navigateur, ADMIN_EMAIL, "pas-le-bon-mot-de-passe")
    alerte = _attendre(navigateur, ec.visibility_of_element_located((By.CSS_SELECTOR, ".err")))
    _attendre(navigateur, lambda d: "incorrect" in alerte.text)


@avec_compte
def test_admin_cree_un_tuteur_qui_se_connecte(navigateur):
    _se_connecter(navigateur, ADMIN_EMAIL, ADMIN_MDP)
    _attendre(navigateur, ec.url_contains("/admin"))
    _attendre(navigateur, ec.text_to_be_present_in_element((By.TAG_NAME, "h1"), "Dashboard"))

    # Navigation de gauche : Utilisateurs (back office)
    _bouton(navigateur, "Utilisateurs").click()
    _attendre(navigateur, ec.url_contains("/admin/utilisateurs"))
    _bouton(navigateur, "Ajouter un compte").click()
    modal = _attendre(navigateur, ec.visibility_of_element_located((By.CSS_SELECTOR, ".modal")))
    email = f"tuteur.e2e.{os.getpid()}@aipm.test"
    mdp = "e2e-" + os.urandom(9).hex()
    modal.find_element(By.XPATH, ".//label[contains(., 'Nom')]//input").send_keys("Tuteur E2E")
    modal.find_element(By.CSS_SELECTOR, "input[type=email]").send_keys(email)
    modal.find_element(By.XPATH, ".//select/option[@value='tuteur']").click()
    champ_mdp = modal.find_element(By.XPATH, ".//label[contains(., 'Mot de passe')]//input")
    champ_mdp.clear()
    champ_mdp.send_keys(mdp)
    modal.find_element(By.XPATH, ".//button[normalize-space()='Créer le compte']").click()
    _attendre(navigateur, ec.invisibility_of_element_located((By.CSS_SELECTOR, ".modal")))
    _attendre(navigateur, ec.text_to_be_present_in_element((By.CSS_SELECTOR, "table.users"), email))

    # Le tuteur se connecte et arrive dans son espace ; le back office lui est fermé
    _se_connecter(navigateur, email, mdp)
    _attendre(navigateur, ec.url_contains("/tuteur"))
    _attendre(navigateur, ec.text_to_be_present_in_element((By.TAG_NAME, "h1"), "Espace tuteur"))
    navigateur.get(f"{FRONTEND_URL}/admin")
    _attendre(navigateur, lambda d: d.current_url.rstrip("/") == FRONTEND_URL.rstrip("/"))


@avec_compte
def test_pages_ressources_accessibles(navigateur):
    """Sources, glossaire et aide s'ouvrent (plus de 404 ni de lien mort)."""
    _se_connecter(navigateur, ADMIN_EMAIL, ADMIN_MDP)
    _attendre(navigateur, ec.url_contains("/admin"))
    for chemin, titre in [("/sources", "Sources"), ("/glossaire", "Glossaire"), ("/aide", "Aide")]:
        navigateur.get(f"{FRONTEND_URL}{chemin}")
        _attendre(navigateur, ec.text_to_be_present_in_element((By.TAG_NAME, "h1"), titre))
