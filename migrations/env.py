"""Lien entre Alembic et nos tables. Lancer : uv run alembic upgrade head"""

from logging.config import fileConfig

from alembic import context
from sqlalchemy import create_engine, pool

from aipm_agents.config import Reglages
from aipm_agents.db.modeles import Base

config = context.config
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# Les tables décrites dans aipm_agents/db/modeles.py : Alembic les compare à la base
target_metadata = Base.metadata

# L'adresse de la base vient de .env (DATABASE_URL), jamais du dépôt
URL = Reglages().database_url


def run_migrations_offline() -> None:
    """Écrit le SQL sans se connecter (uv run alembic upgrade head --sql)."""
    context.configure(
        url=URL,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """Applique les migrations sur la base."""
    moteur = create_engine(URL, poolclass=pool.NullPool)
    with moteur.connect() as connexion:
        context.configure(connection=connexion, target_metadata=target_metadata)
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
