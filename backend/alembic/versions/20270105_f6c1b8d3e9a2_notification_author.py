"""Who changed a watched page, on the notification about it (independent review after
spec 2027-01-01-seitenbaum-design.md).

The page's own `updated_by` also names whoever locked it for AI, tagged or marked it, so
the entry named the wrong person. `author_at` is when that change was made: one handled
late never takes the name of a later one. Nullable columns, expand-only: the previous
release neither writes nor reads them.

Revision ID: f6c1b8d3e9a2
Revises: e4a8c2f6b1d7
Create Date: 2027-01-05 09:00:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "f6c1b8d3e9a2"
down_revision: str | None = "e4a8c2f6b1d7"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("notification", sa.Column("author_type", sa.String(16)))
    op.add_column("notification", sa.Column("author_id", postgresql.UUID(as_uuid=True)))
    op.add_column("notification", sa.Column("author_at", sa.DateTime(timezone=True)))


def downgrade() -> None:
    op.drop_column("notification", "author_at")
    op.drop_column("notification", "author_id")
    op.drop_column("notification", "author_type")
