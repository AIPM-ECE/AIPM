"""Client du modèle de langage, derrière une interface commune.

DeepSeek expose une API au format OpenAI : le même client sert pour DeepSeek,
OpenAI, Ollama ou vLLM. Changer de fournisseur = changer LLM_BASE_URL et LLM_MODEL.
"""

from typing import Protocol

from openai import OpenAI

from aipm_agents.config import Reglages


class ModeleLangage(Protocol):
    def generer(self, systeme: str, utilisateur: str) -> str: ...


class ClientCompatibleOpenAI:
    def __init__(self, reglages: Reglages | None = None) -> None:
        self.reglages = reglages or Reglages()
        self._client: OpenAI | None = None

    def generer(self, systeme: str, utilisateur: str) -> str:
        if (
            self._client is None
        ):  # créé au premier appel : pas d'erreur si la clé manque au démarrage
            self._client = OpenAI(
                base_url=self.reglages.llm_base_url, api_key=self.reglages.llm_api_key
            )
        reponse = self._client.chat.completions.create(
            model=self.reglages.llm_model,
            temperature=self.reglages.llm_temperature,
            messages=[
                {"role": "system", "content": systeme},
                {"role": "user", "content": utilisateur},
            ],
        )
        return reponse.choices[0].message.content or ""


class ModeleFactice:
    """Pour les tests et la démo hors ligne : renvoie une réponse fixe et garde l'appel."""

    def __init__(self, texte: str = "Réponse de test [1].") -> None:
        self.texte = texte
        self.dernier_appel: tuple[str, str] | None = None

    def generer(self, systeme: str, utilisateur: str) -> str:
        self.dernier_appel = (systeme, utilisateur)
        return self.texte
