"""m10 sync notifications (plan M10 task 13c, decision 7): the activity entry of a
linked calendar's account.

- `notification.calendar_account_id` (nullable, cascading with the account): the
  reason `calendar_sync` (the account failed five times in a row, needs its person to
  connect again, kept a conflict or a link turned too large), one per person and
  account (`uq_notification_calendar_account`), renewed by each further cause.

This migration only widens: replacing the target check drops the one an earlier
revision made and creates the wider one in the same transaction (`contract_of`, plan
M10 decision 7, so `check_migrations` lets the drop pass). The new target check is
"calendar_account_id IS NULL AND <the old condition>" or the new target alone, so every
row valid before stays valid (`tests/test_sync_notification_schema.py`). The reason
`calendar_sync` is in the reason check since the migration of task 4. The previous
release (1.0.0) never writes the new column or reason.

Revision ID: f4b8d2e6a1c9
Revises: e3a7c9d1f5b2
Create Date: 2027-01-28 09:00:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "f4b8d2e6a1c9"
down_revision: str | None = "e3a7c9d1f5b2"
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
BEFORE_TARGET = (
    f"(calendar_subscription_id IS NULL AND ({_BEFORE_SUBSCRIPTIONS}))"
    " OR (calendar_subscription_id IS NOT NULL AND message_id IS NULL"
    " AND conversation_id IS NULL AND proposal_id IS NULL AND skill_proposal_id IS NULL"
    " AND space_id IS NULL AND automation_id IS NULL AND account_id IS NULL"
    " AND calendar_event_id IS NULL)"
)
TARGET = (
    f"(calendar_account_id IS NULL AND ({BEFORE_TARGET}))"
    " OR (calendar_account_id IS NOT NULL AND message_id IS NULL"
    " AND conversation_id IS NULL AND proposal_id IS NULL AND skill_proposal_id IS NULL"
    " AND space_id IS NULL AND automation_id IS NULL AND account_id IS NULL"
    " AND calendar_event_id IS NULL AND calendar_subscription_id IS NULL)"
)


def _replace_target(condition: str) -> None:
    op.drop_constraint(op.f("ck_notification_target"), "notification", type_="check")
    op.create_check_constraint(op.f("ck_notification_target"), "notification", condition)


def upgrade() -> None:
    op.add_column("notification", sa.Column("calendar_account_id", sa.UUID(), nullable=True))
    op.create_foreign_key(
        op.f("fk_notification_calendar_account_id_calendar_account"),
        "notification",
        "calendar_account",
        ["calendar_account_id"],
        ["id"],
        ondelete="CASCADE",
    )
    op.create_index(
        "uq_notification_calendar_account",
        "notification",
        ["user_id", "calendar_account_id", "reason"],
        unique=True,
        postgresql_where=sa.text("calendar_account_id IS NOT NULL"),
    )
    op.create_index(
        "ix_notification_calendar_account_id", "notification", ["calendar_account_id"]
    )
    _replace_target(TARGET)


def downgrade() -> None:
    op.execute("DELETE FROM notification WHERE calendar_account_id IS NOT NULL")
    _replace_target(BEFORE_TARGET)
    op.drop_index("ix_notification_calendar_account_id", table_name="notification")
    op.drop_index("uq_notification_calendar_account", table_name="notification")
    op.drop_constraint(
        op.f("fk_notification_calendar_account_id_calendar_account"),
        "notification",
        type_="foreignkey",
    )
    op.drop_column("notification", "calendar_account_id")
