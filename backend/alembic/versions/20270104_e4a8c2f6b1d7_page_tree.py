"""Watched pages, and pages as templates (spec 2027-01-01-seitenbaum-design.md).

- `page_watch`: which pages a person watches, with or without those below.
- `notification.page_id` and the reason `page_watch`: a watched page changed.
- `page.is_template`: new pages may be made from it.

Everything is expand-only but for the two checks of `notification`, which are replaced by
wider ones (`contract_of`): "page_id IS NULL AND <the old target>" or the new target alone,
and the old reasons plus `page_watch`, so every row valid before stays valid. The previous
release never writes the table, the columns or the reason, and its activity view lists only
the reasons it knows.

Revision ID: e4a8c2f6b1d7
Revises: d9b3e7f1a5c4
Create Date: 2027-01-04 09:00:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "e4a8c2f6b1d7"
down_revision: str | None = "d9b3e7f1a5c4"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None
contract_of = "b7d2f4a8c6e1"

_REASONS = (
    "'mention', 'reply', 'assignment', 'ticket_comment', 'proposal', 'approval', 'question',"
    " 'run_stopped', 'skill_proposal', 'automation', 'review_due', 'signup', 'totp_locked',"
    " 'invitation', 'invite_reply', 'event_reminder', 'event_proposal', 'calendar_sync',"
    " 'calendar_paused', 'drive_reconnect', 'mail_paused', 'backup_drive'"
)
BEFORE_REASONS = f"reason IN ({_REASONS})"
REASONS = f"reason IN ({_REASONS}, 'page_watch')"
_TARGET_BEFORE_ACCOUNTS = (
    "(message_id IS NOT NULL AND conversation_id IS NOT NULL AND proposal_id IS NULL"
    " AND skill_proposal_id IS NULL AND space_id IS NULL AND automation_id IS NULL)"
    " OR (message_id IS NULL AND conversation_id IS NULL AND proposal_id IS NOT NULL"
    " AND skill_proposal_id IS NULL AND space_id IS NOT NULL AND automation_id IS NULL)"
    " OR (message_id IS NULL AND conversation_id IS NULL AND proposal_id IS NULL"
    " AND skill_proposal_id IS NOT NULL AND automation_id IS NULL)"
    " OR (message_id IS NULL AND conversation_id IS NULL AND proposal_id IS NULL"
    " AND skill_proposal_id IS NULL AND space_id IS NULL AND automation_id IS NOT NULL)"
)
_TARGET_BEFORE_EVENTS = (
    f"(account_id IS NULL AND ({_TARGET_BEFORE_ACCOUNTS}))"
    " OR (account_id IS NOT NULL AND message_id IS NULL AND conversation_id IS NULL"
    " AND proposal_id IS NULL AND skill_proposal_id IS NULL AND space_id IS NULL"
    " AND automation_id IS NULL)"
)
_TARGET_BEFORE_SUBSCRIPTIONS = (
    f"(calendar_event_id IS NULL AND ({_TARGET_BEFORE_EVENTS}))"
    " OR (calendar_event_id IS NOT NULL AND message_id IS NULL AND conversation_id IS NULL"
    " AND proposal_id IS NULL AND skill_proposal_id IS NULL AND space_id IS NULL"
    " AND automation_id IS NULL AND account_id IS NULL)"
)
_TARGET_BEFORE_SYNC = (
    f"(calendar_subscription_id IS NULL AND ({_TARGET_BEFORE_SUBSCRIPTIONS}))"
    " OR (calendar_subscription_id IS NOT NULL AND message_id IS NULL"
    " AND conversation_id IS NULL AND proposal_id IS NULL AND skill_proposal_id IS NULL"
    " AND space_id IS NULL AND automation_id IS NULL AND account_id IS NULL"
    " AND calendar_event_id IS NULL)"
)
_TARGET_BEFORE_PROPOSALS = (
    f"(calendar_account_id IS NULL AND ({_TARGET_BEFORE_SYNC}))"
    " OR (calendar_account_id IS NOT NULL AND message_id IS NULL"
    " AND conversation_id IS NULL AND proposal_id IS NULL AND skill_proposal_id IS NULL"
    " AND space_id IS NULL AND automation_id IS NULL AND account_id IS NULL"
    " AND calendar_event_id IS NULL AND calendar_subscription_id IS NULL)"
)
_TARGET_BEFORE_DRIVE = (
    f"(event_proposal_id IS NULL AND ({_TARGET_BEFORE_PROPOSALS}))"
    " OR (event_proposal_id IS NOT NULL AND message_id IS NULL"
    " AND conversation_id IS NULL AND proposal_id IS NULL AND skill_proposal_id IS NULL"
    " AND space_id IS NULL AND automation_id IS NULL AND account_id IS NULL"
    " AND calendar_event_id IS NULL AND calendar_subscription_id IS NULL"
    " AND calendar_account_id IS NULL)"
)
_TARGET_BEFORE_MAIL = (
    f"(drive_account_id IS NULL AND ({_TARGET_BEFORE_DRIVE}))"
    " OR (drive_account_id IS NOT NULL AND message_id IS NULL"
    " AND conversation_id IS NULL AND proposal_id IS NULL AND skill_proposal_id IS NULL"
    " AND space_id IS NULL AND automation_id IS NULL AND account_id IS NULL"
    " AND calendar_event_id IS NULL AND calendar_subscription_id IS NULL"
    " AND calendar_account_id IS NULL AND event_proposal_id IS NULL)"
)
BEFORE_TARGET = (
    f"(mailbox_id IS NULL AND ({_TARGET_BEFORE_MAIL}))"
    " OR (mailbox_id IS NOT NULL AND message_id IS NULL"
    " AND conversation_id IS NULL AND proposal_id IS NULL AND skill_proposal_id IS NULL"
    " AND space_id IS NULL AND automation_id IS NULL AND account_id IS NULL"
    " AND calendar_event_id IS NULL AND calendar_subscription_id IS NULL"
    " AND calendar_account_id IS NULL AND event_proposal_id IS NULL"
    " AND drive_account_id IS NULL)"
)
TARGET = (
    f"(page_id IS NULL AND ({BEFORE_TARGET}))"
    " OR (page_id IS NOT NULL AND message_id IS NULL"
    " AND conversation_id IS NULL AND proposal_id IS NULL AND skill_proposal_id IS NULL"
    " AND space_id IS NULL AND automation_id IS NULL AND account_id IS NULL"
    " AND calendar_event_id IS NULL AND calendar_subscription_id IS NULL"
    " AND calendar_account_id IS NULL AND event_proposal_id IS NULL"
    " AND drive_account_id IS NULL AND mailbox_id IS NULL)"
)


def _replace(name: str, condition: str) -> None:
    op.drop_constraint(op.f(f"ck_notification_{name}"), "notification", type_="check")
    op.execute(
        f"ALTER TABLE notification ADD CONSTRAINT ck_notification_{name}"
        f" CHECK ({condition}) NOT VALID"
    )
    op.execute(f"ALTER TABLE notification VALIDATE CONSTRAINT ck_notification_{name}")


def _gone_with(column: str, table: str) -> sa.ForeignKeyConstraint:
    name = op.f(f"fk_page_watch_{column}_{table}")
    return sa.ForeignKeyConstraint([column], [f"{table}.id"], name=name, ondelete="CASCADE")


def upgrade() -> None:
    op.create_table(
        "page_watch",
        sa.Column("user_id", sa.UUID(), nullable=False),
        sa.Column("page_id", sa.UUID(), nullable=False),
        sa.Column("with_children", sa.Boolean(), nullable=False),
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("org_id", sa.UUID(), nullable=False),
        _gone_with("user_id", "app_user"),
        _gone_with("page_id", "page"),
        _gone_with("org_id", "organization"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_page_watch")),
        sa.UniqueConstraint("user_id", "page_id", name=op.f("uq_page_watch_user_id_page_id")),
    )
    op.create_index(op.f("ix_page_watch_org_id"), "page_watch", ["org_id"])
    op.create_index("ix_page_watch_page_id", "page_watch", ["page_id"])
    op.add_column(
        "page",
        sa.Column("is_template", sa.Boolean(), server_default=sa.text("false"), nullable=False),
    )
    op.add_column("notification", sa.Column("page_id", sa.UUID(), nullable=True))
    op.create_foreign_key(
        op.f("fk_notification_page_id_page"),
        "notification",
        "page",
        ["page_id"],
        ["id"],
        ondelete="CASCADE",
    )
    op.create_index(
        "uq_notification_page",
        "notification",
        ["user_id", "page_id", "reason"],
        unique=True,
        postgresql_where=sa.text("page_id IS NOT NULL"),
    )
    op.create_index("ix_notification_page_id", "notification", ["page_id"])
    _replace("reason", REASONS)
    _replace("target", TARGET)


def downgrade() -> None:
    op.execute("DELETE FROM notification WHERE page_id IS NOT NULL")
    _replace("target", BEFORE_TARGET)
    _replace("reason", BEFORE_REASONS)
    op.drop_column("notification", "page_id")
    op.drop_column("page", "is_template")
    op.drop_table("page_watch")
