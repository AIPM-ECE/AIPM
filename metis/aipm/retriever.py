"""Recherche des extraits pertinents (algorithme BM25, sans dépendance externe).

Choix pour le prototype : BM25 est un moteur de recherche par mots-clés,
gratuit, instantané et qui tourne sans carte graphique. Les questions sont
souvent en français alors que plusieurs modèles de l'école sont en anglais :
le glossaire de l'école (data/glossaire.csv) sert donc à enrichir la requête
avec les termes anglais équivalents.

Évolution prévue : remplacer ou compléter par des embeddings multilingues
(index vectoriel FAISS/Chroma) via la même interface `Retriever.search`.
"""

from __future__ import annotations

import csv
import json
import math
import re
import unicodedata
from collections import Counter
from dataclasses import dataclass

from . import config

STOPWORDS = {
    "a",
    "au",
    "aux",
    "avec",
    "ce",
    "ces",
    "cet",
    "cette",
    "dans",
    "de",
    "des",
    "du",
    "elle",
    "en",
    "et",
    "est",
    "etre",
    "il",
    "ils",
    "je",
    "la",
    "le",
    "les",
    "leur",
    "lui",
    "ma",
    "mais",
    "me",
    "meme",
    "mes",
    "moi",
    "mon",
    "ne",
    "nos",
    "notre",
    "nous",
    "on",
    "ou",
    "par",
    "pas",
    "pour",
    "qu",
    "que",
    "qui",
    "sa",
    "se",
    "ses",
    "son",
    "sur",
    "ta",
    "te",
    "tes",
    "toi",
    "ton",
    "tu",
    "un",
    "une",
    "vos",
    "votre",
    "vous",
    "y",
    "comment",
    "quoi",
    "quel",
    "quelle",
    "quels",
    "quelles",
    "faut",
    "fait",
    "faire",
    "dois",
    "doit",
    "peux",
    "peut",
    "est-ce",
    "c",
    "d",
    "l",
    "j",
    "m",
    "n",
    "s",
    "t",
    "the",
    "an",
    "and",
    "or",
    "of",
    "to",
    "in",
    "for",
    "with",
    "is",
    "are",
    "be",
    "by",
    "as",
    "at",
    "it",
    "this",
    "that",
    "from",
    "how",
    "what",
    "which",
    "who",
    "should",
    "can",
    "do",
    "does",
    "i",
    "we",
    "you",
    "my",
    "our",
    "your",
    "us",
}


def normalize(text: str) -> str:
    text = unicodedata.normalize("NFKD", text.lower())
    return "".join(ch for ch in text if not unicodedata.combining(ch))


def stem(token: str) -> str:
    """Racinisation très simple (pluriels FR/EN) pour rapprocher risque/risques/risks."""
    for suffix in ("ements", "ement", "ations", "ation", "ies", "es", "s"):
        if len(token) > len(suffix) + 3 and token.endswith(suffix):
            return token[: -len(suffix)]
    return token


def tokenize(text: str) -> list[str]:
    return [
        stem(t)
        for t in re.findall(r"[a-z0-9]+", normalize(text))
        if t not in STOPWORDS and len(t) > 1
    ]


def load_glossary() -> list[tuple[str, str]]:
    if not config.GLOSSARY_FILE.exists():
        return []
    with config.GLOSSARY_FILE.open(encoding="utf-8-sig", newline="") as f:
        return [(normalize(r["terme_fr"]), r["termes_en"]) for r in csv.DictReader(f)]


@dataclass
class Hit:
    chunk: dict
    score: float


class Retriever:
    def __init__(self, k1: float = 1.5, b: float = 0.75):
        if not config.CHUNKS_FILE.exists():
            raise FileNotFoundError("Index absent. Lance d'abord : python -m aipm.ingest")
        self.chunks: list[dict] = json.loads(config.CHUNKS_FILE.read_text(encoding="utf-8"))
        self.glossary = load_glossary()
        self.k1, self.b = k1, b
        # Le titre est ajouté au texte indexé : il porte souvent le sujet du document.
        self.docs = [
            Counter(tokenize(c["titre"] + " " + c["titre"] + " " + c["texte"])) for c in self.chunks
        ]
        self.lengths = [sum(d.values()) for d in self.docs]
        self.avg_len = sum(self.lengths) / max(len(self.lengths), 1)
        df: Counter = Counter()
        for d in self.docs:
            df.update(d.keys())
        n = len(self.docs)
        self.idf = {t: math.log(1 + (n - f + 0.5) / (f + 0.5)) for t, f in df.items()}

    def expand_query(self, query: str) -> str:
        """Ajoute les équivalents anglais des termes du glossaire présents dans la question."""
        q = normalize(query)
        extra = [en for fr, en in self.glossary if re.search(rf"\b{re.escape(fr)}\b", q)]
        return query + " " + " ".join(extra)

    def search(
        self,
        query: str,
        k: int = config.TOP_K,
        type_filter: str | None = None,
        dossier: str | None = None,
    ) -> list[Hit]:
        """Renvoie les k meilleurs extraits.

        Sans filtre, on réserve des places aux deux types de sources (école et
        général) : sinon le document général, rédigé en français, écrase les
        modèles de l'école rédigés en anglais. L'assistant peut ainsi toujours
        comparer la règle de l'école et la bonne pratique générale.

        Avec `dossier` (version agents), on ne cherche que dans data/raw/<dossier>/ :
        chaque agent ne consulte que ses propres documents.
        """
        if type_filter is None and dossier is None:
            n_general = min(2, k // 3)
            hits = self.search(query, k - n_general, "ecole") + self.search(
                query, n_general, "general"
            )
            return sorted(hits, key=lambda h: h.score, reverse=True)
        terms = tokenize(self.expand_query(query))
        scores = []
        for i, doc in enumerate(self.docs):
            if type_filter and self.chunks[i]["type"] != type_filter:
                continue
            if dossier and not self.chunks[i]["source"].startswith(dossier + "/"):
                continue
            s = 0.0
            norm = self.k1 * (1 - self.b + self.b * self.lengths[i] / self.avg_len)
            for t in terms:
                tf = doc.get(t)
                if tf:
                    s += self.idf[t] * tf * (self.k1 + 1) / (tf + norm)
            if s > 0:
                scores.append((s, i))
        scores.sort(reverse=True)
        hits: list[Hit] = []
        per_source: Counter = Counter()
        for s, i in scores:
            src = self.chunks[i]["source"]
            if per_source[src] >= 2:  # diversité : max 2 extraits par document
                continue
            per_source[src] += 1
            hits.append(Hit(self.chunks[i], round(s, 2)))
            if len(hits) >= k:
                break
        return hits
