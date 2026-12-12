"""Connexion JWT, droits par rôle, back office et espace tuteur (sans base de données)."""

import secrets

import pytest
from fastapi.testclient import TestClient

from aipm_agents.llm import ModeleFactice
from aipm_backend.auth import depot_comptes
from aipm_backend.comptes import DepotComptesMemoire, QuestionVue
from aipm_backend.depot import DepotMemoire
from aipm_backend.main import app, depot, modele_langage, recherche
from aipm_backend.securite import (
    Limiteur,
    creer_jeton,
    hacher,
    limiteur_comptes,
    limiteur_ip,
    verifier,
)

from .test_api import RechercheFixe

# Mots de passe tirés au hasard à chaque lancement : aucun secret dans le dépôt
MDP = {role: secrets.token_urlsafe(12) for role in ("membre", "chef_de_projet", "tuteur", "admin")}


@pytest.fixture
def client():
    comptes = DepotComptesMemoire()
    for role, mdp in MDP.items():
        comptes.creer(role.title(), f"{role}@ece.fr", role, hacher(mdp))
    projets = DepotMemoire()
    projets.creer_projet("AIPM")
    app.dependency_overrides.update(
        {
            depot: lambda: projets,
            depot_comptes: lambda: comptes,
            modele_langage: ModeleFactice,
            recherche: RechercheFixe,
            limiteur_comptes: lambda: par_compte,
            limiteur_ip: lambda: par_ip,
        }
    )
    par_compte, par_ip = Limiteur(5, 900), Limiteur(30, 900)
    c = TestClient(app)
    c.comptes, c.projets = comptes, projets
    yield c
    app.dependency_overrides.clear()


def entete(client, role):
    r = client.post("/auth/login", json={"email": f"{role}@ece.fr", "mot_de_passe": MDP[role]})
    assert r.status_code == 200
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def test_empreinte_scrypt():
    empreinte = hacher("un mot de passe")
    assert empreinte.startswith("scrypt$") and "un mot de passe" not in empreinte
    assert verifier("un mot de passe", empreinte)
    assert not verifier("autre chose", empreinte)
    assert not verifier("x", None) and not verifier("x", "n'importe quoi")


def test_connexion_renvoie_jeton_et_compte(client):
    r = client.post("/auth/login", json={"email": "Admin@ECE.fr", "mot_de_passe": MDP["admin"]})
    corps = r.json()
    assert r.status_code == 200 and corps["token_type"] == "bearer"
    assert corps["utilisateur"]["role"] == "admin"
    assert "mot_de_passe" not in corps["utilisateur"]
    assert client.comptes.par_email("admin@ece.fr").derniere_connexion is not None


@pytest.mark.parametrize(
    "email, mdp", [("admin@ece.fr", "mauvais"), ("inconnu@ece.fr", "peu importe")]
)
def test_connexion_refusee_meme_message(client, email, mdp):
    r = client.post("/auth/login", json={"email": email, "mot_de_passe": mdp})
    assert r.status_code == 401 and r.json()["detail"] == "E-mail ou mot de passe incorrect"


def test_compte_desactive_ne_peut_plus_se_connecter_ni_utiliser_son_jeton(client):
    h = entete(client, "membre")
    client.comptes.modifier(client.comptes.par_email("membre@ece.fr").id, {"actif": False})
    assert client.get("/auth/me", headers=h).status_code == 401
    r = client.post("/auth/login", json={"email": "membre@ece.fr", "mot_de_passe": MDP["membre"]})
    assert r.status_code == 401


def test_me_sans_jeton_ou_jeton_faux(client):
    assert client.get("/auth/me").status_code == 401
    assert client.get("/auth/me", headers={"Authorization": "Bearer abc"}).status_code == 401


def test_jeton_expire_refuse(client, monkeypatch):
    from aipm_backend import securite

    monkeypatch.setattr(securite.reglages_auth(), "jwt_duree_minutes", -1)
    jeton, _ = creer_jeton(1, "membre")
    assert client.get("/auth/me", headers={"Authorization": f"Bearer {jeton}"}).status_code == 401


@pytest.mark.parametrize(
    "role, admin_ok, tuteur_ok",
    [("membre", 403, 403), ("chef_de_projet", 403, 403), ("tuteur", 403, 200), ("admin", 200, 200)],
)
def test_droits_par_role(client, role, admin_ok, tuteur_ok):
    h = entete(client, role)
    assert client.get("/admin/utilisateurs", headers=h).status_code == admin_ok
    assert client.get("/tuteur/questions", headers=h).status_code == tuteur_ok


def test_admin_cree_modifie_et_desactive_un_compte(client):
    h = entete(client, "admin")
    nouveau = {
        "nom": "Prof Test",
        "email": "prof@ece.fr",
        "role": "tuteur",
        "mot_de_passe": "x" * 12,
    }
    r = client.post("/admin/utilisateurs", json=nouveau, headers=h)
    assert r.status_code == 201 and r.json()["role"] == "tuteur"
    assert client.post("/admin/utilisateurs", json=nouveau, headers=h).status_code == 409
    cid = r.json()["id"]
    r = client.patch(
        f"/admin/utilisateurs/{cid}", json={"role": "membre", "actif": False}, headers=h
    )
    assert r.json()["role"] == "membre" and r.json()["actif"] is False
    assert len(client.get("/admin/utilisateurs", headers=h).json()) == 5


def test_admin_reinitialise_un_mot_de_passe(client):
    h = entete(client, "admin")
    cid = client.comptes.par_email("membre@ece.fr").id
    client.patch(f"/admin/utilisateurs/{cid}", json={"mot_de_passe": "nouveau-mdp-12"}, headers=h)
    r = client.post(
        "/auth/login", json={"email": "membre@ece.fr", "mot_de_passe": "nouveau-mdp-12"}
    )
    assert r.status_code == 200


def test_mot_de_passe_trop_court_ou_email_invalide(client):
    h = entete(client, "admin")
    base = {"nom": "X", "email": "x@ece.fr", "role": "membre", "mot_de_passe": "court"}
    assert client.post("/admin/utilisateurs", json=base, headers=h).status_code == 422
    base |= {"mot_de_passe": "x" * 12, "email": "pas-un-email"}
    assert client.post("/admin/utilisateurs", json=base, headers=h).status_code == 422


def test_dernier_admin_protege(client):
    h = entete(client, "admin")
    moi = client.comptes.par_email("admin@ece.fr").id
    r = client.patch(f"/admin/utilisateurs/{moi}", json={"role": "membre"}, headers=h)
    assert r.status_code == 409
    # Désactiver un compte qui n'est pas admin reste possible
    autre = client.comptes.creer("Second", "second@ece.fr", "membre", hacher("y" * 12))
    r = client.patch(f"/admin/utilisateurs/{autre.id}", json={"actif": False}, headers=h)
    assert r.status_code == 200


def test_changer_son_mot_de_passe(client):
    h = entete(client, "membre")
    r = client.post("/auth/mot-de-passe", json={"ancien": "faux", "nouveau": "z" * 12}, headers=h)
    assert r.status_code == 400
    r = client.post(
        "/auth/mot-de-passe", json={"ancien": MDP["membre"], "nouveau": "z" * 12}, headers=h
    )
    assert r.status_code == 204


def test_plateforme_seuil_et_maintenance(client):
    h = entete(client, "admin")
    r = client.put(
        "/admin/plateforme",
        json={"seuil_confiance": 0.95, "message_accueil": "Bienvenue", "maintenance": False},
        headers=h,
    )
    assert r.status_code == 200
    assert client.get("/plateforme").json() == {
        "message_accueil": "Bienvenue",
        "maintenance": False,
    }
    # Seuil relevé à 0,95 : le passage à 0,9 ne suffit plus, l'agent refuse
    assert client.post("/projects/1/ask", json={"question": "Rendu ?"}).json()["refus"] is True

    client.put("/admin/plateforme", json={"maintenance": True}, headers=h)
    assert client.post("/projects/1/ask", json={"question": "Rendu ?"}).status_code == 503
    assert (
        client.post("/projects/1/ask", json={"question": "Rendu ?"}, headers=h).status_code == 200
    )


def test_ask_prend_le_role_du_jeton(client):
    h = entete(client, "membre")
    client.post("/projects/1/ask", json={"question": "Rendu ?", "role": "admin"}, headers=h)
    assert client.projets.messages[-1][1] == "membre"


def test_ask_auth_obligatoire(client, monkeypatch):
    from aipm_backend import securite

    monkeypatch.setattr(securite.reglages_auth(), "auth_obligatoire", True)
    assert client.post("/projects/1/ask", json={"question": "Rendu ?"}).status_code == 401
    h = entete(client, "membre")
    assert (
        client.post("/projects/1/ask", json={"question": "Rendu ?"}, headers=h).status_code == 200
    )


def test_tuteur_filtre_refus_et_avis(client):
    client.comptes.questions_vues = [
        QuestionVue(id=1, projet="AIPM", role="membre", question="A", confiance=0.9, refus=False),
        QuestionVue(id=2, projet="AIPM", role="membre", question="B", confiance=0.4, refus=True),
        QuestionVue(
            id=3,
            projet="AIPM",
            role="chef_de_projet",
            question="C",
            confiance=0.85,
            refus=False,
            pouces_bas=1,
            commentaires=["Source fausse"],
        ),
    ]
    h = entete(client, "tuteur")
    assert len(client.get("/tuteur/questions", headers=h).json()) == 3
    assert [q["id"] for q in client.get("/tuteur/questions?refus=true", headers=h).json()] == [2]
    avis = client.get("/tuteur/questions?avis_negatif=true", headers=h).json()
    assert avis[0]["commentaires"] == ["Source fausse"]


def test_trop_d_essais_bloque_le_compte(client):
    for _ in range(5):
        r = client.post("/auth/login", json={"email": "admin@ece.fr", "mot_de_passe": "faux"})
        assert r.status_code == 401
    r = client.post("/auth/login", json={"email": "admin@ece.fr", "mot_de_passe": MDP["admin"]})
    assert r.status_code == 429 and int(r.headers["Retry-After"]) > 0
    # Les autres comptes ne sont pas bloqués
    r = client.post("/auth/login", json={"email": "membre@ece.fr", "mot_de_passe": MDP["membre"]})
    assert r.status_code == 200


def test_limiteur_oublie_apres_la_fenetre(monkeypatch):
    from aipm_backend import securite

    temps = [1000.0]
    monkeypatch.setattr(securite, "monotonic", lambda: temps[0])
    lim = Limiteur(essais=2, fenetre_s=60)
    lim.echec("x")
    lim.echec("x")
    assert lim.attente("x") > 0
    temps[0] += 61
    assert lim.attente("x") == 0


def test_avis_sur_une_reponse(client):
    r = client.post("/projects/1/ask", json={"question": "Rendu ?"}).json()
    mid = r["message_id"]
    assert mid == 1
    avis = {"message_id": mid, "pouce": -1, "commentaire": "  Source fausse  "}
    assert client.post("/feedback", json=avis).status_code == 201
    assert client.projets.retours == [(1, -1, "Source fausse")]
    assert client.post("/feedback", json={"message_id": 99, "pouce": 1}).status_code == 404
    assert client.post("/feedback", json={"message_id": mid, "pouce": 0}).status_code == 422


def test_premier_admin_cree_une_seule_fois(monkeypatch):
    from aipm_backend import securite
    from aipm_backend.auth import amorcer_admin

    r = securite.reglages_auth()
    monkeypatch.setattr(r, "admin_email", "premier@ece.fr")
    monkeypatch.setattr(r, "admin_mot_de_passe", "mot-de-passe-long")
    comptes = DepotComptesMemoire()
    assert amorcer_admin(comptes) is True
    assert comptes.par_email("premier@ece.fr").role == "admin"
    assert verifier("mot-de-passe-long", comptes.par_email("premier@ece.fr").mot_de_passe)
    assert amorcer_admin(comptes) is False  # un admin existe déjà : rien ne change
    monkeypatch.setattr(r, "admin_mot_de_passe", "court")
    assert amorcer_admin(DepotComptesMemoire()) is False


# ---------- Connexion ECE (Entra ID), avec une fausse clé « Microsoft » ----------

TENANT = "11111111-2222-3333-4444-555555555555"
APPLI = "aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee"


@pytest.fixture
def entra(client, monkeypatch):
    from cryptography.hazmat.primitives.asymmetric import rsa

    from aipm_backend import securite

    cle = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    r = securite.reglages_auth()
    monkeypatch.setattr(r, "entra_tenant_id", TENANT)
    monkeypatch.setattr(r, "entra_client_id", APPLI)
    monkeypatch.setattr(securite, "cle_publique_entra", lambda _jeton: cle.public_key())
    return cle


def id_token(cle, email="membre@ece.fr", nonce="n" * 24, aud=APPLI, tid=TENANT):
    import time

    import jwt

    charge = {
        "iss": f"https://login.microsoftonline.com/{tid}/v2.0",
        "aud": aud,
        "tid": tid,
        "exp": int(time.time()) + 600,
        "nonce": nonce,
        "preferred_username": email,
    }
    return jwt.encode(charge, cle, algorithm="RS256")


def test_config_entra(client, entra):
    assert client.get("/auth/entra/config").json() == {
        "actif": True,
        "tenant_id": TENANT,
        "client_id": APPLI,
    }


def test_config_entra_inactive_avec_valeurs_factices(client, monkeypatch):
    from aipm_backend import securite

    monkeypatch.setattr(securite.reglages_auth(), "entra_tenant_id", "ci")
    monkeypatch.setattr(securite.reglages_auth(), "entra_client_id", "ci")
    assert client.get("/auth/entra/config").json()["actif"] is False
    corps = {"id_token": "x" * 30, "nonce": "n" * 24}
    assert client.post("/auth/entra", json=corps).status_code == 404


def test_connexion_entra_reussie(client, entra):
    r = client.post("/auth/entra", json={"id_token": id_token(entra), "nonce": "n" * 24})
    assert r.status_code == 200 and r.json()["utilisateur"]["role"] == "membre"


@pytest.mark.parametrize(
    "modif, code",
    [
        ({"nonce": "autre-nonce-0123456789"}, 401),
        ({"aud": "une-autre-appli"}, 401),
        ({"tid": "99999999-2222-3333-4444-555555555555"}, 401),
        ({"email": "inconnu@ece.fr"}, 403),
    ],
)
def test_connexion_entra_refusee(client, entra, modif, code):
    jeton = id_token(entra, **modif)
    r = client.post("/auth/entra", json={"id_token": jeton, "nonce": "n" * 24})
    assert r.status_code == code


def test_connexion_entra_signature_d_une_autre_cle(client, entra):
    from cryptography.hazmat.primitives.asymmetric import rsa

    pirate = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    r = client.post("/auth/entra", json={"id_token": id_token(pirate), "nonce": "n" * 24})
    assert r.status_code == 401
