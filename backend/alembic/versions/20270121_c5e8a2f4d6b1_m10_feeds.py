"""m10 feeds (plan M10 task 8a, decision 11): outgoing iCalendar feeds
(`calendar_feed`: a person's feed of one calendar or of "Meine Termine", only the
SHA-256 of its token) and the organisation's switch for them
(`calendar_setting.feeds_enabled`, behind the derived right `calendar.feed`; off).

Expand only: a new table and a column with a server default. The previous release
(1.0.0) neither reads nor writes them.

Revision ID: c5e8a2f4d6b1
Revises: b4d6f8a2c9e3
Create Date: 2027-01-21 09:00:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "c5e8a2f4d6b1"
down_revision: str | None = "b4d6f8a2c9e3"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "calendar_setting",
        sa.Column("feeds_enabled", sa.Boolean(), server_default=sa.text("false"), nullable=False),
    )
    op.create_table(
        "calendar_feed",
        sa.Column("user_id", sa.UUID(), nullable=False),
        sa.Column("calendar_id", sa.UUID(), nullable=True),
        sa.Column("busy_only", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.Column("token_hash", sa.LargeBinary(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("last_used_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("org_id", sa.UUID(), nullable=False),
        sa.CheckConstraint(
            "octet_length(token_hash) = 32", name=op.f("ck_calendar_feed_token_hash")
        ),
        sa.ForeignKeyConstraint(
            ["calendar_id"],
            ["calendar.id"],
            name=op.f("fk_calendar_feed_calendar_id_calendar"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["org_id"],
            ["organization.id"],
            name=op.f("fk_calendar_feed_org_id_organization"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["app_user.id"],
            name=op.f("fk_calendar_feed_user_id_app_user"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_calendar_feed")),
        sa.UniqueConstraint("token_hash", name=op.f("uq_calendar_feed_token_hash")),
    )
    op.create_index(
        op.f("ix_calendar_feed_calendar_id"), "calendar_feed", ["calendar_id"], unique=False
    )
    op.create_index(op.f("ix_calendar_feed_org_id"), "calendar_feed", ["org_id"], unique=False)
    op.create_index(op.f("ix_calendar_feed_user_id"), "calendar_feed", ["user_id"], unique=False)


def downgrade() -> None:
    op.drop_index(op.f("ix_calendar_feed_user_id"), table_name="calendar_feed")
    op.drop_index(op.f("ix_calendar_feed_org_id"), table_name="calendar_feed")
    op.drop_index(op.f("ix_calendar_feed_calendar_id"), table_name="calendar_feed")
    op.drop_table("calendar_feed")
    op.drop_column("calendar_setting", "feeds_enabled")
