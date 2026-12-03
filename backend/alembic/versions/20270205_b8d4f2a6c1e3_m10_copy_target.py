"""m10 copy target (plan M10 task 16, decision 15, I17): mirror copies of a person's
events into one of her linked calendars.

- `calendar_account.copy_link_id` (nullable, foreign key `calendar_link.id`, `ON
  DELETE SET NULL`, made after both tables exist: the two refer to each other): the
  link her copies go to; a partial index serves the foreign key.
- `calendar_event_link.copy` (not null, default false): the event link stands for a
  copy of an event of another calendar (one made here under our remote id, or a remote
  event her provider holds whose UID matched one she takes part in); a copy never
  becomes an event of the mirrored calendar.

This migration only adds columns (one with a default); the previous release (1.0.0)
knows no calendar accounts or links.

Revision ID: b8d4f2a6c1e3
Revises: a7c3e9f1b5d4
Create Date: 2027-02-05 09:00:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "b8d4f2a6c1e3"
down_revision: str | None = "a7c3e9f1b5d4"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "calendar_account",
        sa.Column("copy_link_id", postgresql.UUID(as_uuid=True), nullable=True),
    )
    op.create_foreign_key(
        op.f("fk_calendar_account_copy_link_id_calendar_link"),
        "calendar_account",
        "calendar_link",
        ["copy_link_id"],
        ["id"],
        ondelete="SET NULL",
    )
    op.create_index(
        "ix_calendar_account_copy_link_id",
        "calendar_account",
        ["copy_link_id"],
        postgresql_where=sa.text("copy_link_id IS NOT NULL"),
    )
    op.add_column(
        "calendar_event_link",
        sa.Column("copy", sa.Boolean(), nullable=False, server_default=sa.text("false")),
    )


def downgrade() -> None:
    op.drop_column("calendar_event_link", "copy")
    op.drop_index("ix_calendar_account_copy_link_id", table_name="calendar_account")
    op.drop_constraint(
        op.f("fk_calendar_account_copy_link_id_calendar_link"),
        "calendar_account",
        type_="foreignkey",
    )
    op.drop_column("calendar_account", "copy_link_id")
