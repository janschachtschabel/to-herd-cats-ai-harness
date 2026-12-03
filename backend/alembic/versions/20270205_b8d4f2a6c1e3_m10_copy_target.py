"""m10 copy target (plan M10 task 16, decision 15, I17): mirror copies of a person's
events into one of her linked calendars.

- `calendar_account.copy_link_id` (nullable, foreign key `calendar_link.id`, `ON
  DELETE SET NULL`, made after both tables exist: the two refer to each other): the
  link her copies go to; a partial index serves the foreign key.
- `calendar_event_link.copy` (not null, default false): the event link stands for a
  copy of an event of another calendar (one made here under our remote id, or a remote
  event her provider holds whose UID matched one she takes part in); a copy never
  becomes an event of the mirrored calendar.
- `calendar_event_link.copy_ours` (not null, default false; only with `copy`): the
  copy is one made here under our remote id, as against a remote event linked by its
  UID (review R16-17: never inferred from the id's form).
- `calendar_remote_deletion` (review R16-1): the remote objects of copies whose event
  links went (their event deleted outright, archived, no longer due, the target let
  go), kept per account with the remote calendar's id until a round of the account
  deletes them at the provider; `created_at` for the upkeep (30 days,
  `core/retention.py`).

This migration only adds columns (with defaults) and one table; the previous release
(1.0.0) knows no calendar accounts or links.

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
    op.add_column(
        "calendar_event_link",
        sa.Column("copy_ours", sa.Boolean(), nullable=False, server_default=sa.text("false")),
    )
    op.create_check_constraint(
        op.f("ck_calendar_event_link_copy_ours"), "calendar_event_link", "copy OR NOT copy_ours"
    )
    _remote_deletions()


def _remote_deletions() -> None:
    op.create_table(
        "calendar_remote_deletion",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            nullable=False,
            server_default=sa.text("gen_random_uuid()"),
        ),
        sa.Column("account_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("calendar_remote_id", sa.String(length=1024), nullable=False),
        sa.Column("remote_id", sa.String(length=1024), nullable=False),
        sa.Column("etag", sa.String(length=256), nullable=True),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
        ),
        sa.Column("org_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["account_id"],
            ["calendar_account.id"],
            name=op.f("fk_calendar_remote_deletion_account_id_calendar_account"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["org_id"],
            ["organization.id"],
            name=op.f("fk_calendar_remote_deletion_org_id_organization"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_calendar_remote_deletion")),
    )
    op.create_index(
        "ix_calendar_remote_deletion_account_id", "calendar_remote_deletion", ["account_id"]
    )
    op.create_index(
        "ix_calendar_remote_deletion_created_at", "calendar_remote_deletion", ["created_at"]
    )
    op.create_index(
        op.f("ix_calendar_remote_deletion_org_id"), "calendar_remote_deletion", ["org_id"]
    )


def downgrade() -> None:
    op.drop_table("calendar_remote_deletion")
    op.drop_constraint(
        op.f("ck_calendar_event_link_copy_ours"), "calendar_event_link", type_="check"
    )
    op.drop_column("calendar_event_link", "copy_ours")
    op.drop_column("calendar_event_link", "copy")
    op.drop_index("ix_calendar_account_copy_link_id", table_name="calendar_account")
    op.drop_constraint(
        op.f("fk_calendar_account_copy_link_id_calendar_link"),
        "calendar_account",
        type_="foreignkey",
    )
    op.drop_column("calendar_account", "copy_link_id")
