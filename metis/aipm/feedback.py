"""Enregistrement des avis utilisateurs (👍/👎 + commentaire) dans un fichier JSONL.

Ces avis servent à améliorer l'outil SANS réentraîner l'IA : une mauvaise note
indique un document manquant dans le registre, un terme à ajouter au glossaire
ou une consigne à corriger.
"""

from __future__ import annotations

import json
from datetime import UTC, datetime

from . import config


def save_feedback(
    question: str,
    answer: str,
    rating: str,
    comment: str,
    role: str,
    task: str,
    sources: list[str],
    mode: str,
) -> None:
    config.FEEDBACK_FILE.parent.mkdir(parents=True, exist_ok=True)
    record = {
        "date": datetime.now(UTC).isoformat(timespec="seconds"),
        "note": rating,  # "utile" ou "pas_utile"
        "commentaire": comment,
        "role": role,
        "tache": task,
        "mode": mode,
        "question": question,
        "reponse": answer,
        "sources": sources,
    }
    with config.FEEDBACK_FILE.open("a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")


def load_feedback() -> list[dict]:
    if not config.FEEDBACK_FILE.exists():
        return []
    with config.FEEDBACK_FILE.open(encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]
