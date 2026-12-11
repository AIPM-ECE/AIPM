"""Réglages lus dans l'environnement ou dans .env (jamais de clé dans le code)."""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Reglages(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    llm_base_url: str = "https://api.deepseek.com"
    llm_api_key: str = ""
    llm_model: str = "deepseek-chat"
    llm_temperature: float = 0.0
    # Mesuré le 10/12 sur 6 questions (hors sujet 0,783, vraie question 0,800) : fragile,
    # à régler sur le jeu de test complet
    seuil_confiance: float = 0.79
    modele_embedding: str = "intfloat/multilingual-e5-base"
    database_url: str = "postgresql+psycopg://aipm:aipm@localhost:5432/aipm"
