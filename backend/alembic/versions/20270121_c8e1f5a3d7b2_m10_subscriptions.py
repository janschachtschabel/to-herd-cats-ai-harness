"""m10 subscriptions (plan M10 task 8b, decision 11): calendars filled from an `.ics`
address by the worker.

- `calendar.kind` (`local` by default; `subscription`; `external` for Task 13b): a
  subscription calendar is read-only.
- `calendar_subscription`: one per calendar (cascading with it), the address `enc:`,
  its host, the ETag, when it is due, the lease, failures in a row, the last code,
  the last fetch, the pause, whether the last answer was an empty calendar,
  `version`.
- `calendar_event.organizer_type` admits `system`: the events a fetch writes are the
  installation's, nobody's (nobody is busy by them or reminded of them).
- `notification.calendar_subscription_id` (nullable, cascading): the activity entry
  of the reason `calendar_paused` (a subscription paused after failing), for the
  moderators of its space.

This migration only widens: replacing a check drops the one an earlier revision made
and creates the wider one in the same transaction (`contract_of`, plan M10 decision
7, so `check_migrations` lets the drops pass). The new organiser check admits every
value the old one did; the new reason check every reason the old one did; the new
target check is "calendar_subscription_id IS NULL AND <the old condition>" or the new
target, so every row valid before stays valid (`tests/test_subscription_schema.py`).
The previous release (1.0.0) never writes the new table, column, kind or reason.

Revision ID: c8e1f5a3d7b2
Revises: b4d6f8a2c9e3
Create Date: 2027-01-21 09:00:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "c8e1f5a3d7b2"
down_revision: str | None = "b4d6f8a2c9e3"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None
contract_of = "9e4b6d2f8a17"

_REASONS = (
    "'mention', 'reply', 'assignment', 'ticket_comment', 'proposal', 'approval', 'question',"
    " 'run_stopped', 'skill_proposal', 'automation', 'review_due', 'signup', 'totp_locked',"
    " 'invitation', 'invite_reply', 'event_reminder', 'event_proposal', 'calendar_sync'"
)
BEFORE_REASONS = f"reason IN ({_REASONS})"
REASONS = f"reason IN ({_REASONS}, 'calendar_paused')"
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
BEFORE_TARGET = (
    f"(calendar_event_id IS NULL AND ({_BEFORE_EVENTS}))"
    " OR (calendar_event_id IS NOT NULL AND message_id IS NULL AND conversation_id IS NULL"
    " AND proposal_id IS NULL AND skill_proposal_id IS NULL AND space_id IS NULL"
    " AND automation_id IS NULL AND account_id IS NULL)"
)
TARGET = (
    f"(calendar_subscription_id IS NULL AND ({BEFORE_TARGET}))"
    " OR (calendar_subscription_id IS NOT NULL AND message_id IS NULL"
    " AND conversation_id IS NULL AND proposal_id IS NULL AND skill_proposal_id IS NULL"
    " AND space_id IS NULL AND automation_id IS NULL AND account_id IS NULL"
    " AND calendar_event_id IS NULL)"
)
BEFORE_ORGANIZER = "organizer_type IN ('user', 'agent')"
ORGANIZER = "organizer_type IN ('user', 'agent', 'system')"


def _replace_check(table: str, name: str, condition: str) -> None:
    op.drop_constraint(op.f(f"ck_{table}_{name}"), table, type_="check")
    op.create_check_constraint(op.f(f"ck_{table}_{name}"), table, condition)


def upgrade() -> None:
    op.add_column(
        "calendar",
        sa.Column("kind", sa.String(length=16), server_default="local", nullable=False),
    )
    op.create_check_constraint(
        op.f("ck_calendar_kind"), "calendar", "kind IN ('local', 'subscription', 'external')"
    )
    op.create_table(
        "calendar_subscription",
        sa.Column("calendar_id", sa.UUID(), nullable=False),
        sa.Column("space_id", sa.UUID(), nullable=False),
        sa.Column("url_ref", sa.String(), nullable=False),
        sa.Column("host", sa.String(length=255), nullable=False),
        sa.Column("etag", sa.String(length=256), nullable=True),
        sa.Column("next_fetch_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("leased_until", sa.DateTime(timezone=True), nullable=True),
        sa.Column("failures", sa.Integer(), server_default=sa.text("0"), nullable=False),
        sa.Column("last_code", sa.String(length=64), nullable=True),
        sa.Column("fetched_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("paused_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("answered_empty", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("org_id", sa.UUID(), nullable=False),
        sa.CheckConstraint("failures >= 0", name=op.f("ck_calendar_subscription_failures")),
        sa.ForeignKeyConstraint(
            ["calendar_id", "space_id"],
            ["calendar.id", "calendar.space_id"],
            name=op.f("fk_calendar_subscription_calendar_id_calendar"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["org_id"],
            ["organization.id"],
            name=op.f("fk_calendar_subscription_org_id_organization"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["space_id"],
            ["space.id"],
            name=op.f("fk_calendar_subscription_space_id_space"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_calendar_subscription")),
        sa.UniqueConstraint("calendar_id", name=op.f("uq_calendar_subscription_calendar_id")),
    )
    op.create_index(op.f("ix_calendar_subscription_org_id"), "calendar_subscription", ["org_id"])
    op.create_index(
        "ix_calendar_subscription_space_id", "calendar_subscription", ["space_id", "id"]
    )
    op.create_index(
        "ix_calendar_subscription_due",
        "calendar_subscription",
        ["next_fetch_at"],
        postgresql_where=sa.text("paused_at IS NULL"),
    )
    _replace_check("calendar_event", "organizer_type", ORGANIZER)
    op.add_column("notification", sa.Column("calendar_subscription_id", sa.UUID(), nullable=True))
    op.create_foreign_key(
        op.f("fk_notification_calendar_subscription_id_calendar_subscription"),
        "notification",
        "calendar_subscription",
        ["calendar_subscription_id"],
        ["id"],
        ondelete="CASCADE",
    )
    op.create_index(
        "ix_notification_calendar_subscription_id", "notification", ["calendar_subscription_id"]
    )
    _replace_check("notification", "reason", REASONS)
    _replace_check("notification", "target", TARGET)


def downgrade() -> None:
    op.execute("DELETE FROM notification WHERE calendar_subscription_id IS NOT NULL")
    op.execute("DELETE FROM notification WHERE reason = 'calendar_paused'")
    _replace_check("notification", "target", BEFORE_TARGET)
    _replace_check("notification", "reason", BEFORE_REASONS)
    op.drop_index("ix_notification_calendar_subscription_id", table_name="notification")
    op.drop_constraint(
        op.f("fk_notification_calendar_subscription_id_calendar_subscription"),
        "notification",
        type_="foreignkey",
    )
    op.drop_column("notification", "calendar_subscription_id")
    op.execute("DELETE FROM calendar_event WHERE organizer_type = 'system'")
    _replace_check("calendar_event", "organizer_type", BEFORE_ORGANIZER)
    op.drop_table("calendar_subscription")
    op.execute("UPDATE calendar SET archived_at = now() WHERE kind <> 'local'")  # emptied
    op.drop_constraint(op.f("ck_calendar_kind"), "calendar", type_="check")
    op.drop_column("calendar", "kind")
