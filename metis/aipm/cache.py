"""Réponses de secours pour la démo : chaque réponse d'Hermes est gardée sur le disque.

Si Ollama plante pendant la soutenance, l'agent redonne la dernière réponse obtenue
pour la même question (avec une mention « réponse enregistrée »), au lieu d'un écran vide.
Le fichier se remplit tout seul pendant les répétitions. Chaque compte a le sien (dans son
dossier de projets) : une réponse écrite pour le projet d'un utilisateur ne ressort jamais chez un autre.
"""

from __future__ import annotations

import json
import re
import unicodedata
from datetime import datetime

from . import memoire


def _fichier():
    return memoire.dossier() / "reponses_secours.json"


def _cle(question: str, agent: str, sous_agent: str) -> str:
    q = unicodedata.normalize("NFKD", question.lower())
    q = "".join(c for c in q if not unicodedata.combining(c))
    return f"{agent}|{sous_agent}|{re.sub(r'[^a-z0-9]+', ' ', q).strip()}"


def _lire() -> dict:
    try:
        return json.loads(_fichier().read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}


def garder(question: str, agent: str, sous_agent: str, texte: str) -> None:
    donnees = _lire()
    donnees[_cle(question, agent, sous_agent)] = {
        "texte": texte,
        "date": datetime.now().strftime("%d/%m %H:%M"),
    }
    try:
        _fichier().parent.mkdir(parents=True, exist_ok=True)
        _fichier().write_text(json.dumps(donnees, ensure_ascii=False, indent=1), encoding="utf-8")
    except OSError:
        pass  # le cache est un bonus : ne jamais bloquer une réponse à cause de lui


def retrouver(question: str, agent: str, sous_agent: str) -> dict | None:
    return _lire().get(_cle(question, agent, sous_agent))
