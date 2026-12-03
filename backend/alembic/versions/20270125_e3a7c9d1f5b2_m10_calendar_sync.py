"""m10 calendar sync (plan M10 decisions 12 to 14, task 13b): the tables of linked
calendars, `calendar_account`, `calendar_link`, `calendar_event_link` and
`calendar_sync_conflict`.

Expand only: four new tables. The previous release (1.0.0) never names them.

Revision ID: e3a7c9d1f5b2
Revises: d9f2b4c6e8a1
Create Date: 2027-01-25 09:00:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "e3a7c9d1f5b2"
down_revision: str | None = "d9f2b4c6e8a1"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def _uuid(name: str, *, nullable: bool = False) -> sa.Column:  # type: ignore[type-arg]
    return sa.Column(name, postgresql.UUID(as_uuid=True), nullable=nullable)


def _org() -> sa.Column:  # type: ignore[type-arg]
    return _uuid("org_id")


def _org_fk(table: str) -> sa.ForeignKeyConstraint:
    return sa.ForeignKeyConstraint(
        ["org_id"],
        ["organization.id"],
        name=op.f(f"fk_{table}_org_id_organization"),
        ondelete="CASCADE",
    )


def upgrade() -> None:
    op.create_table(
        "calendar_account",
        _uuid("id"),
        _uuid("user_id"),
        sa.Column("provider", sa.String(length=16), nullable=False),
        _uuid("connector_id"),
        sa.Column("purpose", sa.String(length=16), server_default="calendar", nullable=False),
        sa.Column(
            "origins",
            postgresql.ARRAY(sa.String(length=1024)),
            server_default="{}",
            nullable=False,
        ),
        sa.Column("state", sa.String(length=16), server_default="active", nullable=False),
        sa.Column("next_sync_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("leased_until", sa.DateTime(timezone=True), nullable=True),
        sa.Column("not_before", sa.DateTime(timezone=True), nullable=True),
        sa.Column("failures", sa.Integer(), server_default=sa.text("0"), nullable=False),
        sa.Column("last_code", sa.String(length=64), nullable=True),
        sa.Column("version", sa.Integer(), nullable=False),
        _org(),
        sa.CheckConstraint(
            "provider IN ('google', 'caldav')", name=op.f("ck_calendar_account_provider")
        ),
        sa.CheckConstraint(
            "state IN ('active', 'needs_reconnect', 'failing', 'paused')",
            name=op.f("ck_calendar_account_state"),
        ),
        sa.CheckConstraint("purpose = 'calendar'", name=op.f("ck_calendar_account_purpose")),
        sa.CheckConstraint("failures >= 0", name=op.f("ck_calendar_account_failures")),
        sa.ForeignKeyConstraint(
            ["connector_id", "purpose"],
            ["connector.id", "connector.purpose"],
            name="fk_calendar_account_connector_purpose",
            ondelete="CASCADE",
        ),
        _org_fk("calendar_account"),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["app_user.id"],
            name=op.f("fk_calendar_account_user_id_app_user"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_calendar_account")),
    )
    op.create_index("ix_calendar_account_user_id", "calendar_account", ["user_id"])
    op.create_index("ix_calendar_account_connector_id", "calendar_account", ["connector_id"])
    op.create_index(op.f("ix_calendar_account_org_id"), "calendar_account", ["org_id"])
    op.create_index(
        "ix_calendar_account_due",
        "calendar_account",
        ["next_sync_at"],
        postgresql_where=sa.text("state IN ('active', 'failing')"),
    )

    op.create_table(
        "calendar_link",
        _uuid("id"),
        _uuid("account_id"),
        _uuid("calendar_id"),
        _uuid("space_id"),
        sa.Column("remote_id", sa.String(length=1024), nullable=False),
        sa.Column("mode", sa.String(length=16), nullable=False),
        sa.Column("sync_token", sa.String(length=4096), nullable=True),
        sa.Column("sync_page", sa.String(length=4096), nullable=True),
        sa.Column("full_reads", sa.Integer(), server_default=sa.text("0"), nullable=False),
        sa.Column("state", sa.String(length=16), server_default="ok", nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        _org(),
        sa.CheckConstraint(
            "mode IN ('two_way', 'read_only', 'busy_only')", name=op.f("ck_calendar_link_mode")
        ),
        sa.CheckConstraint("state IN ('ok', 'too_large')", name=op.f("ck_calendar_link_state")),
        sa.ForeignKeyConstraint(
            ["account_id"],
            ["calendar_account.id"],
            name=op.f("fk_calendar_link_account_id_calendar_account"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["calendar_id", "space_id"],
            ["calendar.id", "calendar.space_id"],
            name=op.f("fk_calendar_link_calendar_id_calendar"),
            ondelete="CASCADE",
        ),
        _org_fk("calendar_link"),
        sa.ForeignKeyConstraint(
            ["space_id"],
            ["space.id"],
            name=op.f("fk_calendar_link_space_id_space"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_calendar_link")),
        sa.UniqueConstraint("calendar_id", name=op.f("uq_calendar_link_calendar_id")),
        sa.UniqueConstraint(
            "account_id", "remote_id", name=op.f("uq_calendar_link_account_id_remote_id")
        ),
    )
    op.create_index("ix_calendar_link_space_id", "calendar_link", ["space_id"])
    op.create_index(op.f("ix_calendar_link_org_id"), "calendar_link", ["org_id"])

    op.create_table(
        "calendar_event_link",
        _uuid("id"),
        _uuid("link_id"),
        _uuid("event_id"),
        sa.Column("remote_id", sa.String(length=1024), nullable=False),
        sa.Column("generation", sa.Integer(), server_default=sa.text("0"), nullable=False),
        sa.Column("etag", sa.String(length=256), nullable=True),
        sa.Column("content_hash", sa.LargeBinary(), nullable=True),
        sa.Column("met_in_read", sa.Integer(), nullable=True),
        sa.Column(
            "organiser_is_self", sa.Boolean(), server_default=sa.text("true"), nullable=False
        ),
        sa.Column("state", sa.String(length=16), server_default="pending", nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        _org(),
        sa.CheckConstraint(
            "state IN ('pending', 'synced', 'dirty')", name=op.f("ck_calendar_event_link_state")
        ),
        sa.CheckConstraint("generation >= 0", name=op.f("ck_calendar_event_link_generation")),
        sa.CheckConstraint(
            "octet_length(content_hash) = 32", name=op.f("ck_calendar_event_link_content_hash")
        ),
        sa.ForeignKeyConstraint(
            ["event_id"],
            ["calendar_event.id"],
            name=op.f("fk_calendar_event_link_event_id_calendar_event"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["link_id"],
            ["calendar_link.id"],
            name=op.f("fk_calendar_event_link_link_id_calendar_link"),
            ondelete="CASCADE",
        ),
        _org_fk("calendar_event_link"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_calendar_event_link")),
        sa.UniqueConstraint(
            "link_id", "remote_id", name=op.f("uq_calendar_event_link_link_id_remote_id")
        ),
        sa.UniqueConstraint(
            "link_id", "event_id", name=op.f("uq_calendar_event_link_link_id_event_id")
        ),
    )
    op.create_index("ix_calendar_event_link_event_id", "calendar_event_link", ["event_id"])
    op.create_index(op.f("ix_calendar_event_link_org_id"), "calendar_event_link", ["org_id"])
    op.create_index(
        "ix_calendar_event_link_to_push",
        "calendar_event_link",
        ["link_id"],
        postgresql_where=sa.text("state <> 'synced'"),
    )

    op.create_table(
        "calendar_sync_conflict",
        _uuid("id"),
        _uuid("user_id"),
        _uuid("account_id"),
        _uuid("event_id", nullable=True),
        sa.Column("remote_deleted", sa.Boolean(), nullable=False),
        sa.Column("kept", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        _org(),
        sa.ForeignKeyConstraint(
            ["account_id"],
            ["calendar_account.id"],
            name=op.f("fk_calendar_sync_conflict_account_id_calendar_account"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["event_id"],
            ["calendar_event.id"],
            name=op.f("fk_calendar_sync_conflict_event_id_calendar_event"),
            ondelete="SET NULL",
        ),
        _org_fk("calendar_sync_conflict"),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["app_user.id"],
            name=op.f("fk_calendar_sync_conflict_user_id_app_user"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_calendar_sync_conflict")),
    )
    op.create_index(
        "ix_calendar_sync_conflict_user_id", "calendar_sync_conflict", ["user_id", "created_at"]
    )
    op.create_index(
        "ix_calendar_sync_conflict_account_id", "calendar_sync_conflict", ["account_id"]
    )
    op.create_index(
        "ix_calendar_sync_conflict_created_at", "calendar_sync_conflict", ["created_at"]
    )
    op.create_index(op.f("ix_calendar_sync_conflict_org_id"), "calendar_sync_conflict", ["org_id"])


def downgrade() -> None:
    op.drop_table("calendar_sync_conflict")
    op.drop_table("calendar_event_link")
    op.drop_table("calendar_link")
    op.drop_table("calendar_account")
