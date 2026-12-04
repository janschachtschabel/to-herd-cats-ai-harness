"""m10 event proposals (plan M10 task 19, decisions 7, 15 and 20, I18): agents propose
and write events.

- `calendar_event_proposal`: an event an agent's run proposes to the person who asked,
  decided by her (accepted: the event is made as hers, `event_id`; rejected; open ones
  expire after 14 days, `expires_at`), with `version`. Rows go 30 days after
  `expires_at` (`core/retention.py`).
- `calendar_event.created_by_run_id` (nullable, no foreign key: the AI mark outlives its
  run, like `page_version.run_id`) and `calendar_event.copy_out` (not null, default
  true): false once a run wrote the event after reading a space whose AI policy keeps
  content from `external` places, so no mirror copy takes it out until a person
  changes it.
- `notification.event_proposal_id` (nullable, cascading with the proposal): the reason
  `event_proposal`, one per person and proposal (`uq_notification_event_proposal`).

This migration only widens: replacing the notification's target check drops the one an
earlier revision made and creates the wider one in the same transaction (`contract_of`,
plan M10 decision 7, so `check_migrations` lets the drop pass). The new target check is
"event_proposal_id IS NULL AND <the old condition>" or the new target alone, so every
row valid before stays valid (`tests/test_event_proposal_schema.py`). The reason
`event_proposal` is in the reason check since the migration of task 4. The previous
release (1.0.0) never writes the new columns, the table or the reason.

Revision ID: d6e1a3f7b9c2
Revises: c3f7a9e1d5b8
Create Date: 2027-02-21 09:00:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "d6e1a3f7b9c2"
down_revision: str | None = "c3f7a9e1d5b8"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None
contract_of = "9e4b6d2f8a17"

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
BEFORE_TARGET = (
    f"(calendar_account_id IS NULL AND ({_BEFORE_SYNC}))"
    " OR (calendar_account_id IS NOT NULL AND message_id IS NULL"
    " AND conversation_id IS NULL AND proposal_id IS NULL AND skill_proposal_id IS NULL"
    " AND space_id IS NULL AND automation_id IS NULL AND account_id IS NULL"
    " AND calendar_event_id IS NULL AND calendar_subscription_id IS NULL)"
)
TARGET = (
    f"(event_proposal_id IS NULL AND ({BEFORE_TARGET}))"
    " OR (event_proposal_id IS NOT NULL AND message_id IS NULL"
    " AND conversation_id IS NULL AND proposal_id IS NULL AND skill_proposal_id IS NULL"
    " AND space_id IS NULL AND automation_id IS NULL AND account_id IS NULL"
    " AND calendar_event_id IS NULL AND calendar_subscription_id IS NULL"
    " AND calendar_account_id IS NULL)"
)


def _replace_target(condition: str) -> None:
    op.drop_constraint(op.f("ck_notification_target"), "notification", type_="check")
    op.create_check_constraint(op.f("ck_notification_target"), "notification", condition)


def upgrade() -> None:
    op.add_column(
        "calendar_event",
        sa.Column("created_by_run_id", postgresql.UUID(as_uuid=True), nullable=True),
    )
    op.add_column(
        "calendar_event",
        sa.Column("copy_out", sa.Boolean(), nullable=False, server_default=sa.text("true")),
    )
    _proposals()
    op.add_column(
        "notification",
        sa.Column("event_proposal_id", postgresql.UUID(as_uuid=True), nullable=True),
    )
    op.create_foreign_key(
        op.f("fk_notification_event_proposal_id_calendar_event_proposal"),
        "notification",
        "calendar_event_proposal",
        ["event_proposal_id"],
        ["id"],
        ondelete="CASCADE",
    )
    op.create_index(
        "uq_notification_event_proposal",
        "notification",
        ["user_id", "event_proposal_id", "reason"],
        unique=True,
        postgresql_where=sa.text("event_proposal_id IS NOT NULL"),
    )
    op.create_index("ix_notification_event_proposal_id", "notification", ["event_proposal_id"])
    _replace_target(TARGET)


def _proposals() -> None:
    op.create_table(
        "calendar_event_proposal",
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("agent_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("run_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("calendar_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("title", sa.String(length=300), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("location", sa.String(length=500), nullable=False),
        sa.Column("all_day", sa.Boolean(), nullable=False),
        sa.Column("starts_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("ends_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("tzid", sa.String(length=64), nullable=True),
        sa.Column("rrule", sa.String(length=500), nullable=True),
        sa.Column("visibility", sa.String(length=16), nullable=False),
        sa.Column("busy", sa.Boolean(), nullable=False),
        sa.Column(
            "attendees",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
            server_default=sa.text("'[]'::jsonb"),
        ),
        sa.Column("copy_out", sa.Boolean(), nullable=False),
        sa.Column("state", sa.String(length=16), nullable=False),
        sa.Column("event_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("org_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.CheckConstraint(
            "state IN ('open', 'accepted', 'rejected')",
            name=op.f("ck_calendar_event_proposal_state"),
        ),
        sa.CheckConstraint(
            "visibility IN ('default', 'private')",
            name=op.f("ck_calendar_event_proposal_visibility"),
        ),
        sa.CheckConstraint("ends_at >= starts_at", name=op.f("ck_calendar_event_proposal_times")),
        sa.CheckConstraint(
            "all_day = (tzid IS NULL)", name=op.f("ck_calendar_event_proposal_zone")
        ),
        sa.ForeignKeyConstraint(
            ["agent_id"],
            ["agent.id"],
            name=op.f("fk_calendar_event_proposal_agent_id_agent"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["calendar_id"],
            ["calendar.id"],
            name=op.f("fk_calendar_event_proposal_calendar_id_calendar"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["event_id"],
            ["calendar_event.id"],
            name=op.f("fk_calendar_event_proposal_event_id_calendar_event"),
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["org_id"],
            ["organization.id"],
            name=op.f("fk_calendar_event_proposal_org_id_organization"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["app_user.id"],
            name=op.f("fk_calendar_event_proposal_user_id_app_user"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_calendar_event_proposal")),
    )
    op.create_index(
        "ix_calendar_event_proposal_open",
        "calendar_event_proposal",
        ["user_id", "id"],
        postgresql_where=sa.text("state = 'open'"),
    )
    op.create_index(
        "ix_calendar_event_proposal_expires_at", "calendar_event_proposal", ["expires_at"]
    )
    op.create_index(
        "ix_calendar_event_proposal_calendar_id", "calendar_event_proposal", ["calendar_id"]
    )
    op.create_index("ix_calendar_event_proposal_agent_id", "calendar_event_proposal", ["agent_id"])
    op.create_index(
        op.f("ix_calendar_event_proposal_org_id"), "calendar_event_proposal", ["org_id"]
    )


def downgrade() -> None:
    op.execute("DELETE FROM notification WHERE event_proposal_id IS NOT NULL")
    _replace_target(BEFORE_TARGET)
    op.drop_index("ix_notification_event_proposal_id", table_name="notification")
    op.drop_index("uq_notification_event_proposal", table_name="notification")
    op.drop_constraint(
        op.f("fk_notification_event_proposal_id_calendar_event_proposal"),
        "notification",
        type_="foreignkey",
    )
    op.drop_column("notification", "event_proposal_id")
    op.drop_table("calendar_event_proposal")
    op.drop_column("calendar_event", "copy_out")
    op.drop_column("calendar_event", "created_by_run_id")
