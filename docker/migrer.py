"""Met la base au dernier schéma avant le démarrage de l'API (Compose et Kubernetes).

- attend que PostgreSQL réponde (première installation : la base démarre en même temps) ;
- prend un verrou : si plusieurs pods démarrent ensemble, un seul migre, les autres attendent ;
- après un rollback, la base peut être plus récente que l'image : on la laisse telle quelle
  au lieu d'échouer, sinon le retour arrière serait impossible. Une migration doit donc rester
  compatible avec la version précédente du code (ajouter d'abord, supprimer plus tard).
"""

import os
import sys
import time

from alembic import command
from alembic.config import Config
from alembic.runtime.migration import MigrationContext
from alembic.script import ScriptDirectory
from sqlalchemy import create_engine, pool, text
from sqlalchemy.exc import OperationalError

from aipm_agents.config import Reglages

VERROU = 0x4149504D  # « AIPM » en ASCII : identifiant propre à ces migrations
ATTENTE_S = int(os.environ.get("AIPM_ATTENTE_DB_S", "120"))


def connecter(moteur):
    fin = time.monotonic() + ATTENTE_S
    while True:
        try:
            return moteur.connect()
        except OperationalError as erreur:
            if time.monotonic() >= fin:
                # Le message de PostgreSQL cite l'hôte et le compte, jamais le mot de passe
                sys.exit(f"migrations : échec de connexion après {ATTENTE_S} s : {erreur.orig}")
            time.sleep(2)


def main() -> None:
    config = Config("/app/alembic.ini")
    connues = {r.revision for r in ScriptDirectory.from_config(config).walk_revisions()}
    moteur = create_engine(Reglages().database_url, poolclass=pool.NullPool)
    with connecter(moteur).execution_options(isolation_level="AUTOCOMMIT") as connexion:
        connexion.execute(text("SELECT pg_advisory_lock(:v)"), {"v": VERROU})
        actuelles = set(MigrationContext.configure(connexion).get_current_heads())
        if actuelles - connues:
            print(f"migrations : base plus récente que cette image {sorted(actuelles)}, inchangée")
            return
        command.upgrade(config, "head")
        print("migrations : base à jour")
    # La fermeture de la connexion libère le verrou


if __name__ == "__main__":
    main()
