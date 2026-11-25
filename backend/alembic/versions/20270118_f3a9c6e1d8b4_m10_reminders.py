"""m10 reminders (plan M10 task 6, decision 8): a person's reminders of an event.

- `calendar_event_reminder`: an event row, a person, the minutes before (0 to 40,320),
  when it is next due (`next_at`) and for which occurrence (`occurs_at`), the
  occurrence it last reminded of (`reminded_for`), its firings that failed in a row
  (`fire_errors`, the backoff); one row per event, person and minutes; cascading with
  the event and the person; the due loop takes rows by `next_at` (a partial index).
- `notification.occurs_at` (nullable): the start of the occurrence a reminder is about.
- The unique index of notifications about events becomes
  `(user_id, calendar_event_id, reason, occurs_at) NULLS NOT DISTINCT` (partial, where
  `calendar_event_id IS NOT NULL`): one per person, event and reason as before (every
  row so far has `occurs_at` NULL, which NULLS NOT DISTINCT counts as one value), and a
  reminder one per occurrence.

This migration only widens: it replaces the unique index of `notification` with one
that holds every row the old one held (`contract_of`, so `check_migrations` lets the
drop pass; the old index came after the release, the table is the released one). The
new index is built before the old one goes, both in this transaction. The previous
release never writes the table, the column or the reason; while both run during a
rollout an API process of it lists no reminder (its activity view knows only its own
reasons) and writes invitations as before (`occurs_at` NULL).

Revision ID: f3a9c6e1d8b4
Revises: e2c7a9f4b6d1
Create Date: 2027-01-18 09:00:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "f3a9c6e1d8b4"
down_revision: str | None = "e2c7a9f4b6d1"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None
contract_of = "9e4b6d2f8a17"

EVENT = sa.text("calendar_event_id IS NOT NULL")


def upgrade() -> None:
    op.create_table(
        "calendar_event_reminder",
        sa.Column("event_id", sa.UUID(), nullable=False),
        sa.Column("user_id", sa.UUID(), nullable=False),
        sa.Column("minutes", sa.Integer(), nullable=False),
        sa.Column("next_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("occurs_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("reminded_for", sa.DateTime(timezone=True), nullable=True),
        sa.Column("fire_errors", sa.Integer(), server_default=sa.text("0"), nullable=False),
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("org_id", sa.UUID(), nullable=False),
        sa.CheckConstraint(
            "minutes BETWEEN 0 AND 40320", name=op.f("ck_calendar_event_reminder_minutes")
        ),
        sa.CheckConstraint(
            "fire_errors >= 0", name=op.f("ck_calendar_event_reminder_fire_errors")
        ),
        sa.ForeignKeyConstraint(
            ["event_id"],
            ["calendar_event.id"],
            name=op.f("fk_calendar_event_reminder_event_id_calendar_event"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["app_user.id"],
            name=op.f("fk_calendar_event_reminder_user_id_app_user"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["org_id"],
            ["organization.id"],
            name=op.f("fk_calendar_event_reminder_org_id_organization"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_calendar_event_reminder")),
    )
    op.create_index(
        op.f("ix_calendar_event_reminder_org_id"), "calendar_event_reminder", ["org_id"]
    )
    op.create_index(
        "uq_calendar_event_reminder_person",
        "calendar_event_reminder",
        ["event_id", "user_id", "minutes"],
        unique=True,
    )
    op.create_index(
        "ix_calendar_event_reminder_due",
        "calendar_event_reminder",
        ["next_at"],
        postgresql_where=sa.text("next_at IS NOT NULL"),
    )
    op.create_index("ix_calendar_event_reminder_user_id", "calendar_event_reminder", ["user_id"])
    op.add_column("notification", sa.Column("occurs_at", sa.DateTime(timezone=True), nullable=True))
    op.create_index(
        "uq_notification_calendar_event_occurrence",
        "notification",
        ["user_id", "calendar_event_id", "reason", "occurs_at"],
        unique=True,
        postgresql_where=EVENT,
        postgresql_nulls_not_distinct=True,
    )
    op.drop_index("uq_notification_calendar_event", table_name="notification")


def downgrade() -> None:
    op.execute("DELETE FROM notification WHERE occurs_at IS NOT NULL")
    op.create_index(
        "uq_notification_calendar_event",
        "notification",
        ["user_id", "calendar_event_id", "reason"],
        unique=True,
        postgresql_where=EVENT,
    )
    op.drop_index("uq_notification_calendar_event_occurrence", table_name="notification")
    op.drop_column("notification", "occurs_at")
    op.drop_table("calendar_event_reminder")
