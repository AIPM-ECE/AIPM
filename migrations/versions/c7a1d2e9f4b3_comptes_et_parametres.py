"""comptes (mot de passe, rôle, actif) et paramètres de la plateforme

Revision ID: c7a1d2e9f4b3
Revises: e6feaafa386c
Create Date: 2026-12-12 16:00:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "c7a1d2e9f4b3"
down_revision: str | Sequence[str] | None = "e6feaafa386c"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

ROLES = ("membre", "chef_de_projet", "tuteur", "admin")


def upgrade() -> None:
    op.add_column("utilisateurs", sa.Column("mot_de_passe", sa.String(255), nullable=True))
    op.add_column(
        "utilisateurs",
        sa.Column(
            "role",
            sa.Enum(*ROLES, name="role", native_enum=False, create_constraint=True),
            server_default="membre",
            nullable=False,
        ),
    )
    op.add_column(
        "utilisateurs", sa.Column("actif", sa.Boolean(), server_default="true", nullable=False)
    )
    op.add_column(
        "utilisateurs",
        sa.Column("cree_le", sa.DateTime(), server_default=sa.func.now(), nullable=False),
    )
    op.add_column("utilisateurs", sa.Column("derniere_connexion", sa.DateTime(), nullable=True))
    op.create_table(
        "parametres",
        sa.Column("cle", sa.String(60), primary_key=True),
        sa.Column("valeur", sa.JSON(), nullable=False),
        sa.Column("modifie_le", sa.DateTime(), server_default=sa.func.now(), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("parametres")
    for colonne in ("derniere_connexion", "cree_le", "actif", "role", "mot_de_passe"):
        op.drop_column("utilisateurs", colonne)
