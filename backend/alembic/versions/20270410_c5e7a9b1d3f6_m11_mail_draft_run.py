"""m11 mail draft's run (plan M11 decision 19, task 19).

- `mail_draft.run_id`: the agent's run that wrote the draft (`draft_mail`; no foreign
  key, as `calendar_event.created_by_run_id`: a run's row may go before the draft); a
  run writes at most `mail_writing.MAX_DRAFTS` drafts, counted by it
  (`ix_mail_draft_run_id`).

Expand only: a nullable column and a partial index on a table no release has.

Revision ID: c5e7a9b1d3f6
Revises: a9d4e2f6c8b1
Create Date: 2027-04-10 09:00:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "c5e7a9b1d3f6"
down_revision: str | None = "a9d4e2f6c8b1"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("mail_draft", sa.Column("run_id", postgresql.UUID(as_uuid=True), nullable=True))
    op.create_index(
        op.f("ix_mail_draft_run_id"),
        "mail_draft",
        ["run_id"],
        unique=False,
        postgresql_where=sa.text("run_id IS NOT NULL"),
    )


def downgrade() -> None:
    op.drop_index(op.f("ix_mail_draft_run_id"), table_name="mail_draft")
    op.drop_column("mail_draft", "run_id")
