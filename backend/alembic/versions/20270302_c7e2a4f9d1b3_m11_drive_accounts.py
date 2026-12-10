"""m11 drive accounts (plan M11 task 3, decisions 3 and 25): Drive connections and the
notification `drive_reconnect`.

- `drive_account`: one Google Drive access of a person (`owner_id`) or of a team or
  open space (`space_id`), never both (check `owner`); `connector_id` (`ON DELETE SET
  NULL`: the row stays and reads as `needs_reconnect`), `label`, `google_sub_hash`
  (the keyed digest of the Google account, `drive/identity.py`), `state` (`active`,
  `needs_reconnect`, `paused`) with `pause_code` (`switch_off`, `user_deactivated`)
  exactly while paused, `last_code`, `version`. One per space (`uq_drive_account_space_id`).
- `notification.drive_account_id` (nullable, cascading with the account): the reason
  `drive_reconnect`, one per person and account (`uq_notification_drive_account`).

This migration only widens: replacing the notification's reason and target checks drops
the ones an earlier revision made and creates wider ones in the same transaction
(`contract_of`, plan M11 Global Constraints). The new target check is
"drive_account_id IS NULL AND <the old condition>" or the new target alone, and the new
reason check is the old list plus `drive_reconnect`, so every row valid before stays
valid (`tests/test_drive_account_schema.py`). The previous release (1.0.0) never writes
the table, the column or the reason, and its activity view lists only the reasons it
knows.

Revision ID: c7e2a4f9d1b3
Revises: b5d9e3a7c1f4
Create Date: 2027-03-02 09:00:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "c7e2a4f9d1b3"
down_revision: str | None = "b5d9e3a7c1f4"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None
contract_of = "9e4b6d2f8a17"

_REASONS = (
    "'mention', 'reply', 'assignment', 'ticket_comment', 'proposal', 'approval', 'question',"
    " 'run_stopped', 'skill_proposal', 'automation', 'review_due', 'signup', 'totp_locked',"
    " 'invitation', 'invite_reply', 'event_reminder', 'event_proposal', 'calendar_sync',"
    " 'calendar_paused'"
)
BEFORE_REASONS = f"reason IN ({_REASONS})"
REASONS = f"reason IN ({_REASONS}, 'drive_reconnect')"
_TARGET = (
    "(message_id IS NOT NULL AND conversation_id IS NOT NULL AND proposal_id IS NULL"
    " AND skill_proposal_id IS NULL AND space_id IS NULL AND automation_id IS NULL)"
    " OR (message_id IS NULL AND conversation_id IS NULL AND proposal_id IS NOT NULL"
    " AND skill_proposal_id IS NULL AND space_id IS NOT NULL AND automation_id IS NULL)"
    " OR (message_id IS NULL AND conversation_id IS NULL AND proposal_id IS NULL"
    " AND skill_proposal_id IS NOT NULL AND automation_id IS NULL)"
    " OR (message_id IS NULL AND conversation_id IS NULL AND proposal_id IS NULL"
    " AND skill_proposal_id IS NULL AND space_id IS NULL AND automation_id IS NOT NULL)"
)
_BEFORE_EVENTS = (
    f"(account_id IS NULL AND ({_TARGET}))"
    " OR (account_id IS NOT NULL AND message_id IS NULL AND conversation_id IS NULL"
    " AND proposal_id IS NULL AND skill_proposal_id IS NULL AND space_id IS NULL"
    " AND automation_id IS NULL)"
)
_BEFORE_SUBSCRIPTIONS = (
    f"(calendar_event_id IS NULL AND ({_BEFORE_EVENTS}))"
    " OR (calendar_event_id IS NOT NULL AND message_id IS NULL AND conversation_id IS NULL"
    " AND proposal_id IS NULL AND skill_proposal_id IS NULL AND space_id IS NULL"
    " AND automation_id IS NULL AND account_id IS NULL)"
)
_BEFORE_SYNC = (
    f"(calendar_subscription_id IS NULL AND ({_BEFORE_SUBSCRIPTIONS}))"
    " OR (calendar_subscription_id IS NOT NULL AND message_id IS NULL"
    " AND conversation_id IS NULL AND proposal_id IS NULL AND skill_proposal_id IS NULL"
    " AND space_id IS NULL AND automation_id IS NULL AND account_id IS NULL"
    " AND calendar_event_id IS NULL)"
)
_BEFORE_PROPOSALS = (
    f"(calendar_account_id IS NULL AND ({_BEFORE_SYNC}))"
    " OR (calendar_account_id IS NOT NULL AND message_id IS NULL"
    " AND conversation_id IS NULL AND proposal_id IS NULL AND skill_proposal_id IS NULL"
    " AND space_id IS NULL AND automation_id IS NULL AND account_id IS NULL"
    " AND calendar_event_id IS NULL AND calendar_subscription_id IS NULL)"
)
BEFORE_TARGET = (
    f"(event_proposal_id IS NULL AND ({_BEFORE_PROPOSALS}))"
    " OR (event_proposal_id IS NOT NULL AND message_id IS NULL"
    " AND conversation_id IS NULL AND proposal_id IS NULL AND skill_proposal_id IS NULL"
    " AND space_id IS NULL AND automation_id IS NULL AND account_id IS NULL"
    " AND calendar_event_id IS NULL AND calendar_subscription_id IS NULL"
    " AND calendar_account_id IS NULL)"
)
TARGET = (
    f"(drive_account_id IS NULL AND ({BEFORE_TARGET}))"
    " OR (drive_account_id IS NOT NULL AND message_id IS NULL"
    " AND conversation_id IS NULL AND proposal_id IS NULL AND skill_proposal_id IS NULL"
    " AND space_id IS NULL AND automation_id IS NULL AND account_id IS NULL"
    " AND calendar_event_id IS NULL AND calendar_subscription_id IS NULL"
    " AND calendar_account_id IS NULL AND event_proposal_id IS NULL)"
)


def _replace_check(name: str, condition: str) -> None:
    op.drop_constraint(op.f(f"ck_notification_{name}"), "notification", type_="check")
    op.create_check_constraint(op.f(f"ck_notification_{name}"), "notification", condition)


def upgrade() -> None:
    op.create_table(
        "drive_account",
        sa.Column("owner_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("space_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("connector_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("label", sa.String(length=120), nullable=False),
        sa.Column("google_sub_hash", sa.String(length=96), nullable=True),
        sa.Column("state", sa.String(length=16), nullable=False),
        sa.Column("pause_code", sa.String(length=16), nullable=True),
        sa.Column("last_code", sa.String(length=64), nullable=True),
        sa.Column("version", sa.Integer(), server_default=sa.text("1"), nullable=False),
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("org_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.CheckConstraint(
            "(owner_id IS NULL) <> (space_id IS NULL)", name=op.f("ck_drive_account_owner")
        ),
        sa.CheckConstraint(
            "state IN ('active', 'needs_reconnect', 'paused')",
            name=op.f("ck_drive_account_state"),
        ),
        sa.CheckConstraint(
            "(state = 'paused') = (pause_code IS NOT NULL)"
            " AND (pause_code IS NULL OR pause_code IN ('switch_off', 'user_deactivated'))",
            name=op.f("ck_drive_account_pause_code"),
        ),
        sa.CheckConstraint(
            "char_length(label) BETWEEN 1 AND 120", name=op.f("ck_drive_account_label")
        ),
        sa.ForeignKeyConstraint(
            ["connector_id"],
            ["connector.id"],
            name=op.f("fk_drive_account_connector_id_connector"),
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["org_id"],
            ["organization.id"],
            name=op.f("fk_drive_account_org_id_organization"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["owner_id"],
            ["app_user.id"],
            name=op.f("fk_drive_account_owner_id_app_user"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["space_id"],
            ["space.id"],
            name=op.f("fk_drive_account_space_id_space"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_drive_account")),
    )
    op.create_index(op.f("ix_drive_account_org_id"), "drive_account", ["org_id"])
    op.create_index("ix_drive_account_owner_id", "drive_account", ["owner_id"])
    op.create_index("uq_drive_account_space_id", "drive_account", ["space_id"], unique=True)
    op.create_index("ix_drive_account_connector_id", "drive_account", ["connector_id"])
    op.add_column(
        "notification",
        sa.Column("drive_account_id", postgresql.UUID(as_uuid=True), nullable=True),
    )
    op.create_foreign_key(
        op.f("fk_notification_drive_account_id_drive_account"),
        "notification",
        "drive_account",
        ["drive_account_id"],
        ["id"],
        ondelete="CASCADE",
    )
    op.create_index(
        "uq_notification_drive_account",
        "notification",
        ["user_id", "drive_account_id", "reason"],
        unique=True,
        postgresql_where=sa.text("drive_account_id IS NOT NULL"),
    )
    op.create_index("ix_notification_drive_account_id", "notification", ["drive_account_id"])
    _replace_check("reason", REASONS)
    _replace_check("target", TARGET)


def downgrade() -> None:
    op.execute("DELETE FROM notification WHERE drive_account_id IS NOT NULL")
    op.execute("DELETE FROM notification WHERE reason = 'drive_reconnect'")
    _replace_check("target", BEFORE_TARGET)
    _replace_check("reason", BEFORE_REASONS)
    op.drop_index("ix_notification_drive_account_id", table_name="notification")
    op.drop_index("uq_notification_drive_account", table_name="notification")
    op.drop_constraint(
        op.f("fk_notification_drive_account_id_drive_account"),
        "notification",
        type_="foreignkey",
    )
    op.drop_column("notification", "drive_account_id")
    op.drop_table("drive_account")
