"""m11 drive links (plan M11 task 4, decision 7): `drive_link`, a Google Drive file or
folder attached to exactly one page, ticket or space (check `target`), always naming the
target's space; the connection it came through (`account_id`, `ON DELETE SET NULL`) and
whether that was the space's (`via_space`); the checked `file_id`, the `title`, `mime`
and `is_folder` read when attached; `no_ai`; who attached it; `version`. One link per
target and file (three partial unique indexes); `ix_drive_link_locked` finds a file
locked for AI anywhere in the organisation.

A new table only: the previous release (1.0.0) never reads or writes it.

Revision ID: d8f3b1a6c4e9
Revises: c7e2a4f9d1b3
Create Date: 2027-03-03 09:00:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "d8f3b1a6c4e9"
down_revision: str | None = "c7e2a4f9d1b3"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def _fk(column: str, table: str, ondelete: str = "CASCADE") -> sa.ForeignKeyConstraint:
    return sa.ForeignKeyConstraint(
        [column],
        [f"{table}.id"],
        name=op.f(f"fk_drive_link_{column}_{table}"),
        ondelete=ondelete,
    )


def upgrade() -> None:
    op.create_table(
        "drive_link",
        sa.Column("space_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("page_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("ticket_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("space_target", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.Column("account_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("via_space", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.Column("file_id", sa.String(length=128), nullable=False),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("mime", sa.String(length=255), nullable=False),
        sa.Column("is_folder", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.Column("no_ai", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.Column("added_by_type", sa.String(length=16), nullable=False),
        sa.Column("added_by_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.Column("version", sa.Integer(), server_default=sa.text("1"), nullable=False),
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("org_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.CheckConstraint(
            "(page_id IS NOT NULL)::int + (ticket_id IS NOT NULL)::int + space_target::int = 1",
            name=op.f("ck_drive_link_target"),
        ),
        sa.CheckConstraint(
            "file_id ~ '^[A-Za-z0-9_-]{1,128}$'", name=op.f("ck_drive_link_file_id")
        ),
        sa.CheckConstraint(
            "char_length(title) BETWEEN 1 AND 255", name=op.f("ck_drive_link_title")
        ),
        sa.CheckConstraint(
            "added_by_type IN ('user', 'agent')", name=op.f("ck_drive_link_added_by_type")
        ),
        _fk("space_id", "space"),
        _fk("page_id", "page"),
        _fk("ticket_id", "work_item"),
        _fk("account_id", "drive_account", "SET NULL"),
        _fk("org_id", "organization"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_drive_link")),
    )
    op.create_index(op.f("ix_drive_link_org_id"), "drive_link", ["org_id"])
    op.create_index(
        "uq_drive_link_page_file",
        "drive_link",
        ["page_id", "file_id"],
        unique=True,
        postgresql_where=sa.text("page_id IS NOT NULL"),
    )
    op.create_index(
        "uq_drive_link_ticket_file",
        "drive_link",
        ["ticket_id", "file_id"],
        unique=True,
        postgresql_where=sa.text("ticket_id IS NOT NULL"),
    )
    op.create_index(
        "uq_drive_link_space_file",
        "drive_link",
        ["space_id", "file_id"],
        unique=True,
        postgresql_where=sa.text("space_target"),
    )
    op.create_index("ix_drive_link_file", "drive_link", ["org_id", "file_id"])
    op.create_index(
        "ix_drive_link_locked",
        "drive_link",
        ["org_id", "file_id"],
        postgresql_where=sa.text("no_ai"),
    )
    op.create_index("ix_drive_link_account_id", "drive_link", ["account_id"])
    op.create_index("ix_drive_link_space_id", "drive_link", ["space_id"])


def downgrade() -> None:
    op.drop_table("drive_link")
