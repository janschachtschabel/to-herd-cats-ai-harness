"""m11 mail in tickets (plan M11 task 15a, decisions 18 and 25): the system as a
ticket's reporter, the message kind `mail`, and the notification `mail_paused`.

- `work_item.reporter_type` also takes `system` (a ticket the mail intake made,
  `tickets/intake.create_from_outside`).
- `message.kind` also takes `mail` (a mail the intake posts into a ticket's thread,
  `messaging/mail_messages.post_mail`): like a `system` message it has no author
  (`author_type = 'system'`, `author_id` NULL), so the check `author` now reads
  "`kind IN ('system', 'mail')` ⇔ `author_type = 'system'`".
- The search index over people's and mail messages (`ix_message_search_text`) is built
  concurrently by the next but one migration, `c2e8a4f6b9d3` (review R15a-1), which also
  validates the checks added here `NOT VALID`.
- `notification.mailbox_id` (nullable, cascading with the mailbox): the reason
  `mail_paused`, one per person and mailbox (`uq_notification_mailbox`).

This migration only widens: each replaced check (`ck_work_item_reporter_type`,
`ck_message_kind`, `ck_message_author`, `ck_notification_reason`,
`ck_notification_target`) is dropped and created wider in the same transaction
(`contract_of`, plan M11 Global Constraints), `NOT VALID` so no table is scanned while it
is held (validated by `c2e8a4f6b9d3`), so every row valid before stays valid
(`tests/test_mail_in_tickets_schema.py`). The new target check is "mailbox_id IS NULL
AND <the old condition>" or the new target alone. The previous release (1.0.0) never
writes the new values; its readers of a ticket's reporter and of messages meet them
only once the mail intake (task 15b) runs.

Revision ID: f1c5a9e3d7b4
Revises: d7a3f9c1b5e2
Create Date: 2027-03-27 09:00:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "f1c5a9e3d7b4"
down_revision: str | None = "d7a3f9c1b5e2"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None
contract_of = "9e4b6d2f8a17"

BEFORE_REPORTER = "reporter_type IN ('user', 'agent')"
REPORTER = "reporter_type IN ('user', 'agent', 'system')"
BEFORE_KIND = "kind IN ('human', 'system', 'agent', 'approval', 'question')"
KIND = "kind IN ('human', 'system', 'agent', 'approval', 'question', 'mail')"
BEFORE_AUTHOR = (
    "(kind = 'system') = (author_type = 'system')"
    " AND (author_type = 'system') = (author_id IS NULL)"
    " AND (kind IN ('agent', 'approval', 'question')) = (author_type = 'agent')"
)
AUTHOR = (
    "(kind IN ('system', 'mail')) = (author_type = 'system')"
    " AND (author_type = 'system') = (author_id IS NULL)"
    " AND (kind IN ('agent', 'approval', 'question')) = (author_type = 'agent')"
)
_REASONS = (
    "'mention', 'reply', 'assignment', 'ticket_comment', 'proposal', 'approval', 'question',"
    " 'run_stopped', 'skill_proposal', 'automation', 'review_due', 'signup', 'totp_locked',"
    " 'invitation', 'invite_reply', 'event_reminder', 'event_proposal', 'calendar_sync',"
    " 'calendar_paused', 'drive_reconnect'"
)
BEFORE_REASONS = f"reason IN ({_REASONS})"
REASONS = f"reason IN ({_REASONS}, 'mail_paused')"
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
_BEFORE_DRIVE = (
    f"(event_proposal_id IS NULL AND ({_BEFORE_PROPOSALS}))"
    " OR (event_proposal_id IS NOT NULL AND message_id IS NULL"
    " AND conversation_id IS NULL AND proposal_id IS NULL AND skill_proposal_id IS NULL"
    " AND space_id IS NULL AND automation_id IS NULL AND account_id IS NULL"
    " AND calendar_event_id IS NULL AND calendar_subscription_id IS NULL"
    " AND calendar_account_id IS NULL)"
)
BEFORE_TARGET = (
    f"(drive_account_id IS NULL AND ({_BEFORE_DRIVE}))"
    " OR (drive_account_id IS NOT NULL AND message_id IS NULL"
    " AND conversation_id IS NULL AND proposal_id IS NULL AND skill_proposal_id IS NULL"
    " AND space_id IS NULL AND automation_id IS NULL AND account_id IS NULL"
    " AND calendar_event_id IS NULL AND calendar_subscription_id IS NULL"
    " AND calendar_account_id IS NULL AND event_proposal_id IS NULL)"
)
TARGET = (
    f"(mailbox_id IS NULL AND ({BEFORE_TARGET}))"
    " OR (mailbox_id IS NOT NULL AND message_id IS NULL"
    " AND conversation_id IS NULL AND proposal_id IS NULL AND skill_proposal_id IS NULL"
    " AND space_id IS NULL AND automation_id IS NULL AND account_id IS NULL"
    " AND calendar_event_id IS NULL AND calendar_subscription_id IS NULL"
    " AND calendar_account_id IS NULL AND event_proposal_id IS NULL"
    " AND drive_account_id IS NULL)"
)


def _replace_check(table: str, name: str, condition: str, *, validate: bool = False) -> None:
    """Drop the check and add it `NOT VALID` (no scan while the table is held); the
    upgrade's are validated by `c2e8a4f6b9d3` outside this transaction, the
    downgrade's at once."""
    op.drop_constraint(op.f(f"ck_{table}_{name}"), table, type_="check")
    op.execute(
        f"ALTER TABLE {table} ADD CONSTRAINT ck_{table}_{name} CHECK ({condition}) NOT VALID"
    )
    if validate:
        op.execute(f"ALTER TABLE {table} VALIDATE CONSTRAINT ck_{table}_{name}")


def upgrade() -> None:
    _replace_check("work_item", "reporter_type", REPORTER)
    _replace_check("message", "kind", KIND)
    _replace_check("message", "author", AUTHOR)
    op.add_column(
        "notification", sa.Column("mailbox_id", postgresql.UUID(as_uuid=True), nullable=True)
    )
    op.create_foreign_key(
        op.f("fk_notification_mailbox_id_mailbox"),
        "notification",
        "mailbox",
        ["mailbox_id"],
        ["id"],
        ondelete="CASCADE",
    )
    op.create_index(
        "uq_notification_mailbox",
        "notification",
        ["user_id", "mailbox_id", "reason"],
        unique=True,
        postgresql_where=sa.text("mailbox_id IS NOT NULL"),
    )
    op.create_index("ix_notification_mailbox_id", "notification", ["mailbox_id"])
    _replace_check("notification", "reason", REASONS)
    _replace_check("notification", "target", TARGET)


def downgrade() -> None:
    op.execute("DELETE FROM notification WHERE mailbox_id IS NOT NULL")
    op.execute("DELETE FROM notification WHERE reason = 'mail_paused'")
    _replace_check("notification", "target", BEFORE_TARGET, validate=True)
    _replace_check("notification", "reason", BEFORE_REASONS, validate=True)
    op.drop_index("ix_notification_mailbox_id", table_name="notification")
    op.drop_index("uq_notification_mailbox", table_name="notification")
    op.drop_constraint(
        op.f("fk_notification_mailbox_id_mailbox"), "notification", type_="foreignkey"
    )
    op.drop_column("notification", "mailbox_id")
    # Going below: the mail messages and the system's tickets go with what they made.
    op.execute("DELETE FROM message WHERE kind = 'mail'")
    op.execute("DELETE FROM work_item WHERE reporter_type = 'system'")
    _replace_check("message", "author", BEFORE_AUTHOR, validate=True)
    _replace_check("message", "kind", BEFORE_KIND, validate=True)
    _replace_check("work_item", "reporter_type", BEFORE_REPORTER, validate=True)
