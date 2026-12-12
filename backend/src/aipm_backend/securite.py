"""Mots de passe (scrypt) et jetons de connexion (JWT).

Le mot de passe n'est jamais stocké : seulement une empreinte salée, calculée avec scrypt
(bibliothèque standard de Python). Le jeton JWT est signé avec JWT_SECRET (HS256) et porte
l'identifiant et le rôle de la personne ; il expire après JWT_DUREE_MINUTES.
"""

import base64
import hashlib
import hmac
import logging
import secrets
from datetime import UTC, datetime, timedelta
from functools import lru_cache

import jwt
from pydantic_settings import BaseSettings, SettingsConfigDict

journal = logging.getLogger(__name__)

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
