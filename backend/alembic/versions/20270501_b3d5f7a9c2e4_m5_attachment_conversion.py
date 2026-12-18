"""m5 attachment conversion (plan M5 rest, decisions 4, 5 and 9, task 3).

- `attachment_conversion`: one row per attachment the worker converts to Markdown
  (`attachment_id` the primary key, cascading with its attachment), its state
  (`queued|done|failed`), the code of a failure, the text (only when done), whether it
  was cut, the attempts, when it is due, the worker's lease, when it was converted and
  a `version`; `search_tsv`, generated from the text's first `search_chars`
  characters (German and simple stems; all of them unless PostgreSQL's 1 MiB vector
  would not take them, review M5 RA3-1), with a GIN index for the search (task 5); a partial index on the due time of queued rows.
  Kept with its attachment (`core/retention.py`).

Expand only: a new table. No row is written here: the due loop's backfill makes the
rows of older attachments in batches (decision 5). An older process ignores the
table; going below this revision drops it.

Revision ID: b3d5f7a9c2e4
Revises: f9d5b3a7c1e4
Create Date: 2027-05-01 09:00:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "b3d5f7a9c2e4"
down_revision: str | None = "f9d5b3a7c1e4"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

SEARCH_TSV_SQL = (
    "to_tsvector('german'::regconfig, left(coalesce(markdown, ''), search_chars)) || "
    "to_tsvector('simple'::regconfig, left(coalesce(markdown, ''), search_chars))"
)


def upgrade() -> None:
    op.create_table(
        "attachment_conversion",
        sa.Column("attachment_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("state", sa.String(length=16), nullable=False),
        sa.Column("error_code", sa.String(length=64), nullable=True),
        sa.Column("markdown", sa.Text(), nullable=True),
        sa.Column("search_chars", sa.Integer(), server_default="0", nullable=False),
        sa.Column("truncated", sa.Boolean(), server_default=sa.false(), nullable=False),
        sa.Column("attempts", sa.Integer(), server_default="0", nullable=False),
        sa.Column("next_attempt_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("leased_until", sa.DateTime(timezone=True), nullable=True),
        sa.Column("converted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("version", sa.Integer(), server_default="1", nullable=False),
        sa.Column(
            "search_tsv",
            postgresql.TSVECTOR(),
            sa.Computed(SEARCH_TSV_SQL, persisted=True),
            nullable=True,
        ),
        sa.Column("org_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.CheckConstraint(
            "state IN ('queued', 'done', 'failed')", name=op.f("ck_attachment_conversion_state")
        ),
        sa.CheckConstraint(
            "(state = 'done') = (markdown IS NOT NULL)",
            name=op.f("ck_attachment_conversion_markdown"),
        ),
        sa.CheckConstraint(
            "(state = 'failed') = (error_code IS NOT NULL)",
            name=op.f("ck_attachment_conversion_error_code"),
        ),
        sa.CheckConstraint("attempts >= 0", name=op.f("ck_attachment_conversion_attempts")),
        sa.CheckConstraint("search_chars >= 0", name=op.f("ck_attachment_conversion_search_chars")),
        sa.ForeignKeyConstraint(
            ["attachment_id"],
            ["attachment.id"],
            name=op.f("fk_attachment_conversion_attachment_id_attachment"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["org_id"],
            ["organization.id"],
            name=op.f("fk_attachment_conversion_org_id_organization"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("attachment_id", name=op.f("pk_attachment_conversion")),
    )
    op.create_index(
        op.f("ix_attachment_conversion_org_id"), "attachment_conversion", ["org_id"], unique=False
    )
    op.create_index(
        "ix_attachment_conversion_due",
        "attachment_conversion",
        ["next_attempt_at"],
        unique=False,
        postgresql_where=sa.text("state = 'queued'"),
    )
    op.create_index(
        "ix_attachment_conversion_search_tsv",
        "attachment_conversion",
        ["search_tsv"],
        unique=False,
        postgresql_using="gin",
    )


def downgrade() -> None:
    op.drop_table("attachment_conversion")
