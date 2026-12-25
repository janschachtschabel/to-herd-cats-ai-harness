"""obsidian (spec 2026-12-25-obsidian).

`page.properties`: a note's further properties, YAML as written.

Expand only: new columns with constant defaults (no rewrite).

Revision ID: c6e8a0b2d4f1
Revises: a4c6e8b0d2f7
Create Date: 2027-05-13 09:00:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "c6e8a0b2d4f1"
down_revision: str | None = "a4c6e8b0d2f7"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("page", sa.Column("properties", sa.Text(), server_default="", nullable=False))


def downgrade() -> None:
    op.drop_column("page", "properties")
