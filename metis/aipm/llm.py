"""Appel au modèle : Hermes en local avec Ollama (gratuit, sans clé API) par défaut.

Le modèle se change sans toucher au code (fichier .env) : AIPM_HERMES_MODEL pour un autre
modèle Ollama, ou AIPM_LLM_API=openai + AIPM_LLM_URL (+ AIPM_LLM_KEY) pour une API compatible
OpenAI (LM Studio, OpenRouter, OpenAI…). La liste « Modèle » de la barre latérale change le
modèle Ollama utilisé, parmi ceux installés.

Installer Ollama (ollama.com), puis : ollama pull hermes3:3b
Ollama écoute ensuite sur http://localhost:11434.

Vitesse (mesurée le 12/12 sur RTX 2050, 4 Go) :
- num_ctx fixe et petit (2048) : le modèle tient entièrement sur la carte graphique.
  Un contexte plus grand le fait déborder sur le processeur (3 à 10 fois plus lent).
- Toujours les mêmes options : changer num_ctx d'un appel à l'autre recharge le modèle (5 s).
- keep_alive : le modèle reste chargé entre deux questions au lieu d'être déchargé après 5 min.
"""

from __future__ import annotations

import json
from collections.abc import Iterator

import requests

from . import config, langue


class HermesIndisponible(RuntimeError):
    """Ollama n'est pas lancé, ou le modèle n'est pas téléchargé."""


def _openai() -> bool:
    return config.LLM_API == "openai" and bool(config.LLM_URL)


def _requete_openai(
    consigne: str, question: str, temperature: float, flux: bool, longueur: int | None
) -> requests.Response:
    entetes = {"Authorization": f"Bearer {config.LLM_KEY}"} if config.LLM_KEY else {}
    try:
        reponse = requests.post(
            config.LLM_URL.rstrip("/") + "/chat/completions",
            headers=entetes,
            json={
                "model": config.HERMES_MODEL,
                "messages": [
                    {"role": "system", "content": consigne},
                    {"role": "user", "content": question},
                ],
                "stream": flux,
                "temperature": temperature,
                "max_tokens": longueur or config.HERMES_MAX_TOKENS,
            },
            timeout=config.HERMES_TIMEOUT,
            stream=flux,
        )
    except requests.ConnectionError as e:
        raise HermesIndisponible(f"L'API {config.LLM_URL} ne répond pas.") from e
    if reponse.status_code in (401, 403, 404):
        raise HermesIndisponible(
            f"L'API refuse la demande ({reponse.status_code}) : vérifie l'adresse, "
            f"la clé et le nom du modèle dans .env."
        )
    reponse.raise_for_status()
    return reponse


def modeles_installes() -> list[str]:
    """Modèles Ollama installés sur le PC (liste « Modèle » de la barre latérale)."""
    if _openai():
        return [config.HERMES_MODEL]
    try:
        r = requests.get(config.OLLAMA_URL.replace("/api/chat", "/api/tags"), timeout=3)
        return sorted(m["name"] for m in r.json().get("models", []))
    except (requests.RequestException, ValueError):
        return []


def _requete(
    consigne: str, question: str, temperature: float, flux: bool, longueur: int | None = None
) -> requests.Response:
    if _openai():
        return _requete_openai(consigne, question, temperature, flux, longueur)
    try:
        reponse = requests.post(
            config.OLLAMA_URL,
            json={
                "model": config.HERMES_MODEL,
                "messages": [
                    {"role": "system", "content": consigne},
                    {"role": "user", "content": question},
                ],
                "stream": flux,
                "keep_alive": config.HERMES_KEEP_ALIVE,
                "options": {
                    "temperature": temperature,
                    "num_predict": longueur or config.HERMES_MAX_TOKENS,
                    "num_ctx": config.HERMES_NUM_CTX,
                },
            },
            timeout=config.HERMES_TIMEOUT,
            stream=flux,
        )
    except requests.ConnectionError as e:
        raise HermesIndisponible(
            "Ollama ne répond pas. Lance l'application Ollama, puis réessaie."
        ) from e
    if reponse.status_code == 404:
        raise HermesIndisponible(
            f"Le modèle {config.HERMES_MODEL} n'est pas installé : ollama pull {config.HERMES_MODEL}"
        )
    reponse.raise_for_status()
    return reponse


def demander(
    consigne: str, question: str, temperature: float = 0.2, longueur: int | None = None
) -> str:
    """Envoie une consigne (rôle « system ») et une question à Hermes, renvoie le texte."""
    consigne = langue.consigne(consigne)
    donnees = _requete(consigne, question, temperature, False, longueur).json()
    if _openai():
        return donnees["choices"][0]["message"]["content"].strip()
    return donnees["message"]["content"].strip()


def demander_flux(
    consigne: str, question: str, temperature: float = 0.2, longueur: int | None = None
) -> Iterator[str]:
    """Comme demander(), mais renvoie le texte morceau par morceau, au fur et à mesure."""
    consigne = langue.consigne(consigne)
    with _requete(consigne, question, temperature, True, longueur) as reponse:
        if _openai():
            # Format « server-sent events » : lignes « data: {...} », puis « data: [DONE] »
            for ligne in reponse.iter_lines():
                ligne = ligne.decode("utf-8") if isinstance(ligne, bytes) else ligne
                if not ligne.startswith("data:") or ligne.strip() == "data: [DONE]":
                    continue
                choix = json.loads(ligne[5:]).get("choices") or [{}]
                yield (choix[0].get("delta") or {}).get("content") or ""
            return
        for ligne in reponse.iter_lines():
            if ligne:
                morceau = json.loads(ligne)
                yield morceau.get("message", {}).get("content", "")
                if morceau.get("done"):
                    break


def prechauffer() -> bool:
    """Charge le modèle en mémoire sans rien générer (à appeler au lancement de l'appli).

    Renvoie False si Ollama ne répond pas : l'appli peut alors prévenir tout de suite.
    """
    if _openai():
        return True  # API distante : rien à charger, la première question dira si elle répond
    try:
        requests.post(
            config.OLLAMA_URL,
            json={
                "model": config.HERMES_MODEL,
                "messages": [],
                "keep_alive": config.HERMES_KEEP_ALIVE,
                "options": {"num_ctx": config.HERMES_NUM_CTX},
            },
            timeout=config.HERMES_TIMEOUT,
        ).raise_for_status()
        return True
    except requests.RequestException:
        return False
