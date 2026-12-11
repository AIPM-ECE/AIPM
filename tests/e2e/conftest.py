import os

import pytest

SELENIUM_URL = os.environ.get("SELENIUM_URL")  # ex. http://selenium:4444/wd/hub
API_URL = os.environ.get("API_URL")  # URL vue DEPUIS le navigateur (réseau Docker)
FRONTEND_URL = os.environ.get("FRONTEND_URL")


@pytest.fixture(scope="session")
def navigateur():
    if not SELENIUM_URL:
        pytest.skip("SELENIUM_URL non défini : tests E2E ignorés")
    from selenium import webdriver

    options = webdriver.ChromeOptions()
    options.add_argument("--headless=new")
    options.add_argument("--window-size=1366,900")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    driver = webdriver.Remote(command_executor=SELENIUM_URL, options=options)
    driver.implicitly_wait(5)
    yield driver
    driver.quit()


@pytest.fixture(autouse=True)
def capture_en_cas_d_echec(request, navigateur):
    yield
    rapport = getattr(request.node, "rapport_appel", None)
    if rapport is not None and rapport.failed:
        os.makedirs("rapports/e2e", exist_ok=True)
        navigateur.save_screenshot(f"rapports/e2e/{request.node.name}.png")


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    resultat = yield
    if call.when == "call":
        item.rapport_appel = resultat.get_result()
