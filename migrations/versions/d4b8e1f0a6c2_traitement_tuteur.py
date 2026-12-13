"""traitement des questions par le tuteur

Revision ID: d4b8e1f0a6c2
Revises: c7a1d2e9f4b3
Create Date: 2026-12-13 10:00:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "d4b8e1f0a6c2"
down_revision: str | Sequence[str] | None = "c7a1d2e9f4b3"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("messages", sa.Column("traite_le", sa.DateTime(), nullable=True))
    op.add_column("messages", sa.Column("action_tuteur", sa.String(30), nullable=True))
    op.add_column("messages", sa.Column("note_tuteur", sa.Text(), nullable=True))
    # Les tableaux de bord filtrent par date : un index évite de parcourir toute la table
    op.create_index("ix_messages_cree_le", "messages", ["cree_le"])


def downgrade() -> None:
    op.drop_index("ix_messages_cree_le", table_name="messages")
    op.drop_column("messages", "note_tuteur")
    op.drop_column("messages", "action_tuteur")
    op.drop_column("messages", "traite_le")
