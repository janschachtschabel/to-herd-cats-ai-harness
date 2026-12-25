"""backup copies in Google Drive (plan 2026-12-25-backup-nach-google-drive): the purpose
`backup` for OAuth apps and the organisation's one connector of it, the table
`backup_drive`, and the reason `backup_drive` for the owners' notification.

Only widens: each replaced check admits every row the one before admitted. They are
added `NOT VALID` and validated right after, so the scan of `notification` holds the
weaker lock. The previous release never writes the new values; it reads connectors and
apps by purpose and notifications by the reasons it knows, so it meets none of them.

Downgrade: the rows of the new values go first (the copies in Drive stay, and stay
readable with the saved recovery key).

Revision ID: c8d2f4a6b9e1
Revises: c6e8a0b2d4f1
Create Date: 2027-05-14 09:00:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "c8d2f4a6b9e1"
down_revision: str | None = "c6e8a0b2d4f1"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None
contract_of = "a4c6e8b0d2f7"

BEFORE_PURPOSE = "purpose IN ('mcp', 'calendar', 'drive', 'mail')"
PURPOSE = "purpose IN ('mcp', 'calendar', 'drive', 'mail', 'backup')"
BEFORE_OWNER = "purpose = 'mcp' OR (scope IN ('personal', 'space') AND mcp_server_id IS NULL)"
OWNER = "purpose = 'mcp' OR (mcp_server_id IS NULL AND (scope = 'shared') = (purpose = 'backup'))"
_REASONS = (
    "'mention', 'reply', 'assignment', 'ticket_comment', 'proposal', 'approval', 'question',"
    " 'run_stopped', 'skill_proposal', 'automation', 'review_due', 'signup', 'totp_locked',"
    " 'invitation', 'invite_reply', 'event_reminder', 'event_proposal', 'calendar_sync',"
    " 'calendar_paused', 'drive_reconnect', 'mail_paused'"
)
BEFORE_REASONS = f"reason IN ({_REASONS})"
REASONS = f"reason IN ({_REASONS}, 'backup_drive')"


def _replace(table: str, name: str, condition: str) -> None:
    op.drop_constraint(op.f(f"ck_{table}_{name}"), table, type_="check")
    op.execute(
        f"ALTER TABLE {table} ADD CONSTRAINT ck_{table}_{name} CHECK ({condition}) NOT VALID"
    )
    op.execute(f"ALTER TABLE {table} VALIDATE CONSTRAINT ck_{table}_{name}")


def upgrade() -> None:
    _replace("connector", "purpose", PURPOSE)
    _replace("connector", "purpose_personal", OWNER)
    op.create_check_constraint(
        op.f("ck_connector_backup_oauth"), "connector", "purpose <> 'backup' OR auth_kind = 'oauth'"
    )
    _replace("oauth_client", "purpose", PURPOSE)
    _replace("notification", "reason", REASONS)
    moment = sa.DateTime(timezone=True)
    op.create_table(
        "backup_drive",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("org_id", sa.UUID(), nullable=False),
        sa.Column("connector_id", sa.UUID(), nullable=True),
        sa.Column("state", sa.String(16), nullable=False),
        sa.Column("folder_id", sa.String(128), nullable=True),
        sa.Column("keep", sa.Integer(), nullable=False),
        sa.Column("key_ref", sa.Text(), nullable=False),
        sa.Column("key_id", sa.String(16), nullable=False),
        sa.Column("source_id", sa.String(16), nullable=False),
        sa.Column("key_saved_at", moment, nullable=True),
        sa.Column("archive", sa.String(120), nullable=True),
        sa.Column("archive_at", moment, nullable=True),
        sa.Column("copied_at", moment, nullable=True),
        sa.Column("copied_bytes", sa.BigInteger(), nullable=True),
        sa.Column("doing", sa.String(16), nullable=True),
        sa.Column("done_bytes", sa.BigInteger(), nullable=False),
        sa.Column("total_bytes", sa.BigInteger(), nullable=False),
        sa.Column("fetch_id", sa.String(128), nullable=True),
        sa.Column("fetch_name", sa.String(120), nullable=True),
        sa.Column("fetch_key_ref", sa.Text(), nullable=True),
        sa.Column("fetch_code", sa.String(64), nullable=True),
        sa.Column("next_at", moment, nullable=False),
        sa.Column("leased_until", moment, nullable=True),
        sa.Column("failures", sa.Integer(), nullable=False),
        sa.Column("last_code", sa.String(64), nullable=True),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.CheckConstraint(
            "state IN ('active', 'needs_reconnect')", name=op.f("ck_backup_drive_state")
        ),
        sa.CheckConstraint("doing IN ('copy', 'fetch')", name=op.f("ck_backup_drive_doing")),
        sa.CheckConstraint("keep BETWEEN 1 AND 90", name=op.f("ck_backup_drive_keep")),
        sa.CheckConstraint(
            "key_ref LIKE 'enc:%' AND (fetch_key_ref IS NULL OR fetch_key_ref LIKE 'enc:%')",
            name=op.f("ck_backup_drive_keys"),
        ),
        sa.CheckConstraint(
            "(fetch_id IS NULL) = (fetch_name IS NULL)"
            " AND (fetch_id IS NOT NULL OR fetch_key_ref IS NULL)",
            name=op.f("ck_backup_drive_fetch"),
        ),
        sa.ForeignKeyConstraint(
            ["org_id"],
            ["organization.id"],
            name=op.f("fk_backup_drive_org_id_organization"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["connector_id"],
            ["connector.id"],
            name=op.f("fk_backup_drive_connector_id_connector"),
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_backup_drive")),
        sa.UniqueConstraint("org_id", name="uq_backup_drive_org"),
    )
    op.create_index(op.f("ix_backup_drive_org_id"), "backup_drive", ["org_id"])
    op.create_index(op.f("ix_backup_drive_connector_id"), "backup_drive", ["connector_id"])


def downgrade() -> None:
    op.drop_table("backup_drive")
    op.execute("DELETE FROM notification WHERE reason = 'backup_drive'")
    op.execute("DELETE FROM connector WHERE purpose = 'backup'")
    op.execute("DELETE FROM oauth_client WHERE purpose = 'backup'")
    _replace("notification", "reason", BEFORE_REASONS)
    _replace("oauth_client", "purpose", BEFORE_PURPOSE)
    op.drop_constraint(op.f("ck_connector_backup_oauth"), "connector", type_="check")
    _replace("connector", "purpose_personal", BEFORE_OWNER)
    _replace("connector", "purpose", BEFORE_PURPOSE)
