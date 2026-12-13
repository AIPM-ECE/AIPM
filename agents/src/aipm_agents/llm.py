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
            # Pas de nouvel essai automatique : le serveur traite une question à la fois,
            # relancer une question trop lente le bloquerait deux fois de plus.
            self._client = OpenAI(
                base_url=self.reglages.llm_base_url,
                api_key=self.reglages.llm_api_key,
                timeout=self.reglages.llm_timeout_s,
                max_retries=0,
            )
        reponse = self._client.chat.completions.create(
            model=self.reglages.llm_model,
            temperature=self.reglages.llm_temperature,
            max_tokens=self.reglages.llm_max_tokens,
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


class ModeleDemo:
    """Sans clé DeepSeek : renvoie les passages trouvés au lieu d'une réponse rédigée.
    Permet de montrer la recherche et les citations avant d'avoir la clé."""

    def generer(self, systeme: str, utilisateur: str) -> str:
        debut = utilisateur.find("Passages autorisés :")
        fin = utilisateur.find("\n\nQuestion :")
        passages = utilisateur[debut:fin].removeprefix("Passages autorisés :").strip()
        return (
            "Mode démonstration (aucune clé DeepSeek configurée) : "
            "voici les passages qui serviraient à rédiger la réponse.\n\n" + passages
        )
