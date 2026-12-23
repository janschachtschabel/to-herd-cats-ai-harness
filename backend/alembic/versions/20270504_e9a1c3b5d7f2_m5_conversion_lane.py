"""m5 conversion lane (plan M5 rest, decision 12, task 8).

- `attachment_conversion.lane` (`text|docling`, `text` for every row there is and for a
  row a process of the revision before writes): which kind of worker converts the file.
- A partial index on (`lane`, `next_attempt_at`) of queued rows: a worker claims only
  its lane, so files waiting in the other are never walked past.

Expand only: a column with a constant default (no rewrite) and an index beside the one
on the due time alone, which goes in a later contract. Going below this revision drops
both; rows of the lane `docling` go with it (an older worker would take a PDF and fail
it).

Revision ID: e9a1c3b5d7f2
Revises: d7f9b1c3e5a8
Create Date: 2027-05-04 09:00:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "e9a1c3b5d7f2"
down_revision: str | None = "d7f9b1c3e5a8"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

TABLE = "attachment_conversion"
INDEX = "ix_attachment_conversion_lane_due"


def upgrade() -> None:
    op.add_column(
        TABLE, sa.Column("lane", sa.String(length=16), server_default="text", nullable=False)
    )
    op.create_check_constraint(
        op.f("ck_attachment_conversion_lane"), TABLE, "lane IN ('text', 'docling')"
    )
    op.create_index(
        INDEX, TABLE, ["lane", "next_attempt_at"], postgresql_where=sa.text("state = 'queued'")
    )


def downgrade() -> None:
    op.execute("DELETE FROM attachment_conversion WHERE lane = 'docling'")
    op.drop_index(INDEX, table_name=TABLE)
    op.drop_constraint(op.f("ck_attachment_conversion_lane"), TABLE, type_="check")
    op.drop_column(TABLE, "lane")
