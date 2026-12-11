"""Transformation des textes en vecteurs (embeddings), derrière une interface commune.

Sert deux fois : à l'ingestion pour les passages, dans l'API pour chaque question.
Les vecteurs sont normalisés (longueur 1) : leur produit scalaire est la similarité cosinus.
"""

import hashlib
import math
import re
from typing import Protocol

from aipm_agents.db.modeles import DIMENSION


class Encodeur(Protocol):
    def encoder_passages(self, textes: list[str]) -> list[list[float]]: ...
    def encoder_question(self, texte: str) -> list[float]: ...


class EncodeurE5:
    """multilingual-e5-base. Le modèle exige un préfixe : « passage: » pour les documents,
    « query: » pour les questions ; sans lui, les scores sont faussés."""

    def __init__(self, nom: str = "intfloat/multilingual-e5-base") -> None:
        self.nom = nom
        self._modele = None

    def _charger(self):
        if self._modele is None:  # chargé au premier usage : 1,1 Go en mémoire
            from sentence_transformers import SentenceTransformer

            self._modele = SentenceTransformer(self.nom, device="cpu")
        return self._modele

    def encoder_passages(self, textes: list[str]) -> list[list[float]]:
        vecteurs = self._charger().encode(
            [f"passage: {t}" for t in textes], normalize_embeddings=True, batch_size=16
        )
        return vecteurs.tolist()

    def encoder_question(self, texte: str) -> list[float]:
        vecteur = self._charger().encode(f"query: {texte}", normalize_embeddings=True)
        return vecteur.tolist()


class EncodeurFactice:
    """Pour les tests et la CI, sans télécharger de modèle : chaque mot allume une case
    du vecteur. Deux textes qui partagent des mots sont donc proches."""

    def _encoder(self, texte: str) -> list[float]:
        vecteur = [0.0] * DIMENSION
        for mot in re.findall(r"\w+", texte.lower()):
            # md5 sert à répartir les mots, pas à protéger quoi que ce soit
            empreinte = hashlib.md5(mot.encode(), usedforsecurity=False)
            case = int(empreinte.hexdigest(), 16) % DIMENSION
            vecteur[case] += 1.0
        norme = math.sqrt(sum(v * v for v in vecteur)) or 1.0
        return [v / norme for v in vecteur]

    def encoder_passages(self, textes: list[str]) -> list[list[float]]:
        return [self._encoder(t) for t in textes]

    def encoder_question(self, texte: str) -> list[float]:
        return self._encoder(texte)


def similarite(a: list[float], b: list[float]) -> float:
    """Similarité cosinus de deux vecteurs normalisés : 1 = même sens, 0 = sans rapport."""
    return sum(x * y for x, y in zip(a, b, strict=True))
