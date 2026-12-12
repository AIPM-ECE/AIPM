"""Mots de passe (scrypt) et jetons de connexion (JWT).

Le mot de passe n'est jamais stocké : seulement une empreinte salée, calculée avec scrypt
(bibliothèque standard de Python). Le jeton JWT est signé avec JWT_SECRET (HS256) et porte
l'identifiant et le rôle de la personne ; il expire après JWT_DUREE_MINUTES.
"""

import base64
import hashlib
import hmac
import logging
import re
import secrets
from collections import deque
from datetime import UTC, datetime, timedelta
from functools import lru_cache
from threading import Lock
from time import monotonic

import jwt
from pydantic_settings import BaseSettings, SettingsConfigDict

journal = logging.getLogger(__name__)

_GUID = re.compile(r"^[0-9a-fA-F]{8}-([0-9a-fA-F]{4}-){3}[0-9a-fA-F]{12}$")
_TENANT = re.compile(_GUID.pattern + r"|^[a-z0-9-]+(\.[a-z0-9-]+)+$")

# Coût scrypt : environ 16 Mo de mémoire et quelques dizaines de millisecondes par essai,
# ce qui rend les essais de mots de passe en masse très lents.
_N, _R, _P = 2**14, 8, 1
ALGORITHME = "HS256"


class ReglagesAuth(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # Clé de signature des jetons. À fixer en production (Vault), jamais dans le code.
    # Vide : une clé aléatoire est tirée au démarrage (les jetons ne survivent pas à un
    # redémarrage), ce qui suffit en local et dans les tests.
    jwt_secret: str = ""
    jwt_duree_minutes: int = 120
    # True : /projects/{id}/ask exige un jeton. False tant que l'interface et l'évaluation
    # ne l'envoient pas partout ; le rôle vient alors du jeton s'il est présent.
    auth_obligatoire: bool = False
    # Connexion avec le compte ECE (Microsoft Entra ID, flux OpenID Connect). Le client_id
    # n'est pas secret ; le client_secret n'est pas utilisé par ce flux.
    entra_tenant_id: str = ""
    entra_client_id: str = ""
    # Premier admin, créé au démarrage s'il n'existe encore aucun admin (déploiement, CI).
    # Le mot de passe vient de Vault (fichier secret), jamais du code ni d'un dépôt.
    admin_email: str = ""
    admin_nom: str = "Admin pédagogique"
    admin_mot_de_passe: str = ""

    def entra_actif(self) -> bool:
        """Configuré avec de vraies valeurs (un GUID ou un domaine, pas « ci »)."""
        tenant, client = self.entra_tenant_id.strip(), self.entra_client_id.strip()
        return bool(_TENANT.match(tenant) and _GUID.match(client))


@lru_cache
def reglages_auth() -> ReglagesAuth:
    return ReglagesAuth()


@lru_cache
def _cle() -> str:
    cle = reglages_auth().jwt_secret
    if len(cle) >= 32:
        return cle
    if cle:
        raise ValueError("JWT_SECRET doit faire au moins 32 caractères")
    journal.warning("JWT_SECRET absent : clé aléatoire, les jetons expirent au redémarrage")
    return secrets.token_urlsafe(48)


def _b64(octets: bytes) -> str:
    return base64.b64encode(octets).decode()


def hacher(mot_de_passe: str) -> str:
    sel = secrets.token_bytes(16)
    empreinte = hashlib.scrypt(mot_de_passe.encode(), salt=sel, n=_N, r=_R, p=_P, dklen=32)
    return f"scrypt${_N}${_R}${_P}${_b64(sel)}${_b64(empreinte)}"


def verifier(mot_de_passe: str, stocke: str | None) -> bool:
    if not stocke:
        return False
    try:
        nom, n, r, p, sel, empreinte = stocke.split("$")
        if nom != "scrypt":
            return False
        calcul = hashlib.scrypt(
            mot_de_passe.encode(),
            salt=base64.b64decode(sel),
            n=int(n),
            r=int(r),
            p=int(p),
            dklen=32,
        )
    except ValueError:
        return False
    return hmac.compare_digest(calcul, base64.b64decode(empreinte))


# Empreinte factice : vérifiée quand l'e-mail n'existe pas, pour que la réponse prenne le
# même temps et ne révèle pas quels comptes existent.
EMPREINTE_FACTICE = hacher(secrets.token_urlsafe(16))


def creer_jeton(utilisateur_id: int, role: str) -> tuple[str, int]:
    duree = reglages_auth().jwt_duree_minutes * 60
    maintenant = datetime.now(UTC)
    charge = {
        "sub": str(utilisateur_id),
        "role": role,
        "iat": maintenant,
        "exp": maintenant + timedelta(seconds=duree),
    }
    return jwt.encode(charge, _cle(), algorithm=ALGORITHME), duree


def lire_jeton(jeton: str) -> dict:
    """Lève jwt.InvalidTokenError si le jeton est faux, modifié ou expiré."""
    return jwt.decode(jeton, _cle(), algorithms=[ALGORITHME], options={"require": ["exp", "sub"]})


class Limiteur:
    """Freine les essais de mots de passe en série : au-delà de `essais` échecs dans la
    fenêtre, la clé (un e-mail ou une adresse IP) est bloquée jusqu'à ce que le plus ancien
    échec sorte de la fenêtre. En mémoire, par processus : suffisant pour un seul réplica
    de l'API ; à déplacer dans PostgreSQL ou Redis si l'API passe à plusieurs réplicas."""

    def __init__(self, essais: int, fenetre_s: int) -> None:
        self.essais, self.fenetre = essais, fenetre_s
        self._echecs: dict[str, deque[float]] = {}
        self._verrou = Lock()

    def _purger(self, cle: str, maintenant: float) -> deque[float]:
        file = self._echecs.setdefault(cle, deque())
        while file and file[0] <= maintenant - self.fenetre:
            file.popleft()
        return file

    def attente(self, cle: str) -> int:
        """Secondes avant un nouvel essai (0 = autorisé)."""
        with self._verrou:
            maintenant = monotonic()
            file = self._purger(cle, maintenant)
            if len(file) < self.essais:
                return 0
            return max(1, int(file[0] + self.fenetre - maintenant) + 1)

    def echec(self, cle: str) -> None:
        with self._verrou:
            self._purger(cle, monotonic()).append(monotonic())

    def effacer(self, cle: str) -> None:
        with self._verrou:
            self._echecs.pop(cle, None)


@lru_cache
def limiteur_comptes() -> Limiteur:
    """5 échecs par compte en 15 minutes."""
    return Limiteur(essais=5, fenetre_s=15 * 60)


@lru_cache
def limiteur_ip() -> Limiteur:
    """30 échecs par adresse IP en 15 minutes (salle de classe derrière une même IP)."""
    return Limiteur(essais=30, fenetre_s=15 * 60)


# ---------- Connexion avec le compte ECE (Microsoft Entra ID) ----------


@lru_cache
def _cles_microsoft(tenant: str) -> jwt.PyJWKClient:
    # Clés publiques de Microsoft, mises en cache par PyJWKClient
    return jwt.PyJWKClient(f"https://login.microsoftonline.com/{tenant}/discovery/v2.0/keys")


def cle_publique_entra(id_token: str):
    tenant = reglages_auth().entra_tenant_id.strip()
    return _cles_microsoft(tenant).get_signing_key_from_jwt(id_token).key


def verifier_jeton_entra(id_token: str, nonce: str) -> dict:
    """Vérifie un id_token Microsoft : signature (clés publiques du tenant), émetteur,
    application (aud), expiration et nonce (protège contre le rejeu). Lève
    jwt.InvalidTokenError sinon."""
    r = reglages_auth()
    tenant = r.entra_tenant_id.strip()
    charge = jwt.decode(
        id_token,
        cle_publique_entra(id_token),
        algorithms=["RS256"],
        audience=r.entra_client_id.strip(),
        options={"require": ["exp", "iss", "aud", "nonce"]},
    )
    emetteur = charge["iss"]
    attendu = f"https://login.microsoftonline.com/{charge.get('tid', tenant)}/v2.0"
    if emetteur != attendu or (_GUID.match(tenant) and charge.get("tid") != tenant):
        raise jwt.InvalidIssuerError("Émetteur inattendu")
    if not hmac.compare_digest(str(charge["nonce"]), nonce):
        raise jwt.InvalidTokenError("Nonce différent")
    return charge
