"""Réglages lus dans l'environnement ou dans .env (jamais de clé dans le code)."""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Reglages(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    llm_base_url: str = "https://api.deepseek.com"
    llm_api_key: str = ""
    llm_model: str = "deepseek-chat"
    llm_temperature: float = 0.0
    # Modèle local sur processeur : une réponse sans limite pouvait occuper le serveur
    # 4 minutes (mesuré le 12/12). 400 jetons = environ 250 mots, assez pour 2 à 4 phrases.
    llm_max_tokens: int = 400
    llm_timeout_s: float = 120.0
    # 5 passages : sur les 60 questions (13/12), le syllabus manquait déjà parmi 5 pour
    # 3 questions (examen, équipes) ; avec 3, on en perdrait davantage. Le temps se gagne
    # surtout sur la longueur de la réponse (llm_max_tokens).
    k_passages: int = 5
    # Mesuré le 10/12 sur 6 questions (hors sujet 0,783, vraie question 0,800) : fragile,
    # à régler sur le jeu de test complet
    seuil_confiance: float = 0.79
    modele_embedding: str = "intfloat/multilingual-e5-base"
    database_url: str = "postgresql+psycopg://aipm:aipm@localhost:5432/aipm"
