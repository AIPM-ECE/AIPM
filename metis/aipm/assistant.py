"""Orchestration RAG : question -> recherche -> consigne adaptée au rôle -> réponse sourcée."""

from __future__ import annotations

import re
import time
from dataclasses import dataclass, field

from . import config
from .prompts import SYSTEM_PROMPT, build_user_message
from .retriever import Hit, Retriever

UNCERTAIN_MARKER = "⚠️ À valider avec ton tuteur ou ton superviseur."

# Sujets qui demandent toujours une validation humaine (notes, dates officielles, argent,
# règles d'évaluation) : l'assistant n'a pas autorité pour y répondre seul.
SENSITIVE = re.compile(
    r"\b(note|notes|noté|notation|soutenance|jury|examen|rattrapage|date limite|deadline|échéance officielle"
    r"|budget de l'école|dépenser|rembours\w*|grade|validation officielle|redoubl\w*|sanction|plagiat)\b",
    re.IGNORECASE,
)


@dataclass
class Answer:
    text: str
    hits: list[Hit]
    low_support: bool
    mode: str  # "claude" ou "offline"
    latency_s: float
    model: str = ""
    error: str = ""
    usage: dict = field(default_factory=dict)
    needs_review: bool = False  # sources faibles ou sujet sensible -> validation humaine


class Assistant:
    def __init__(self):
        self.retriever = Retriever()
        self._client = None

    @property
    def client(self):
        if self._client is None:
            import anthropic

            self._client = anthropic.Anthropic()
        return self._client

    def ask(
        self,
        question: str,
        role: str = "Membre d'équipe",
        task: str = "Question libre",
        history: list[dict] | None = None,
        k: int = config.TOP_K,
    ) -> Answer:
        start = time.perf_counter()
        hits = self.retriever.search(question, k)
        low_support = not hits or hits[0].score < config.LOW_SUPPORT_SCORE
        needs_review = low_support or bool(SENSITIVE.search(question))

        mode, model, error, usage = "offline", "", "", {}
        if config.llm_enabled():
            messages = list(history or [])
            messages.append(
                {
                    "role": "user",
                    "content": build_user_message(
                        question, hits, role, task, low_support, needs_review
                    ),
                }
            )
            try:
                text, model, usage = self._call_claude(messages)
                mode = "claude"
            except Exception as exc:  # l'interface doit rester utilisable même si l'API échoue
                text, error = self._offline_answer(hits), f"{type(exc).__name__}: {exc}"
        else:
            text = self._offline_answer(hits)

        # Filet de sécurité : l'alerte de validation est garantie, même si l'IA l'oublie.
        if needs_review and UNCERTAIN_MARKER not in text:
            text += "\n\n" + UNCERTAIN_MARKER
        return Answer(
            text,
            hits,
            low_support,
            mode,
            time.perf_counter() - start,
            model,
            error,
            usage,
            needs_review,
        )

    def _call_claude(self, messages: list[dict]) -> tuple[str, str, dict]:
        # `fallbacks: "default"` : si le modèle refuse une requête (filtre de sécurité),
        # l'API relance automatiquement la même requête sur un modèle de secours.
        response = self.client.beta.messages.create(
            model=config.MODEL,
            max_tokens=config.MAX_TOKENS,
            system=SYSTEM_PROMPT,
            messages=messages,
            output_config={"effort": config.EFFORT},
            betas=["server-side-fallback-2026-07-01"],
            fallbacks="default",
        )
        if response.stop_reason == "refusal":
            text = "Je ne peux pas répondre à cette demande.\n\n" + UNCERTAIN_MARKER
        else:
            text = "".join(b.text for b in response.content if b.type == "text").strip()
            if response.stop_reason == "max_tokens":
                text += "\n\n_(Réponse tronquée : la limite de longueur a été atteinte.)_"
        usage = {
            "input_tokens": response.usage.input_tokens,
            "output_tokens": response.usage.output_tokens,
        }
        return text, response.model, usage

    @staticmethod
    def _offline_answer(hits: list[Hit]) -> str:
        """Mode sans LLM : renvoie les extraits les plus pertinents, étiquetés école/général."""
        if not hits:
            return "Je n'ai trouvé aucun document pertinent dans les sources approuvées."
        lines = [
            "**Mode hors ligne** : pas de génération par l'IA. Voici les extraits les plus pertinents "
            "des sources approuvées :",
            "",
        ]
        for i, h in enumerate(hits[:3], 1):
            badge = "🏫 École" if h.chunk["type"] == "ecole" else "📘 Général"
            excerpt = h.chunk["texte"][:600].strip() + ("…" if len(h.chunk["texte"]) > 600 else "")
            lines += [f"**[S{i}] {badge} – {h.chunk['titre']}**", "", excerpt, ""]
        return "\n".join(lines).strip()
