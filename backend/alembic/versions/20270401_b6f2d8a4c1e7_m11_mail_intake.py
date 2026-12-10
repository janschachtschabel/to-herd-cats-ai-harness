"""m11 mail intake (plan M11 task 15b, decision 17): a team mailbox's incoming mail
turned into tickets by the worker.

- `mailbox.intake` (default off): the switch of the intake, a space's mailbox only
  (check `intake_team`); `intake_since`: when it was switched on (nothing before it is
  taken);
- `poll_cursor`: the provider's news cursor (`MailProvider.news`), `last_polled_at`:
  when the last poll that read everything began, `next_poll_at`: when the next is due,
  `leased_until`: the poll loop's lease (`lease_repository.claim`);
- `failures`: polls failed in a row (the fifth pauses it), `stuck_remote_id` and
  `stuck_tries`: a mail whose fetch or write failed, and how often (the third is
  skipped);
- `ix_mailbox_next_poll_at`: the claim's order, among mailboxes with the intake on;
- `ix_mail_ref_mailbox_id_message_id_hash` (refs of messages: whether the intake
  posted a mail already) and `ix_mail_ref_mailbox_id_created_at` (refs of tickets: the
  intake's tickets of the last hour).

Columns on a table no release has: nothing released reads or writes `mailbox`.

Revision ID: b6f2d8a4c1e7
Revises: f1c5a9e3d7b4
Create Date: 2027-04-01 09:00:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "b6f2d8a4c1e7"
down_revision: str | None = "f1c5a9e3d7b4"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "mailbox",
        sa.Column("intake", sa.Boolean(), server_default=sa.text("false"), nullable=False),
    )
    op.add_column("mailbox", sa.Column("intake_since", sa.DateTime(timezone=True)))
    op.add_column("mailbox", sa.Column("poll_cursor", sa.String(512)))
    op.add_column("mailbox", sa.Column("last_polled_at", sa.DateTime(timezone=True)))
    op.add_column("mailbox", sa.Column("next_poll_at", sa.DateTime(timezone=True)))
    op.add_column("mailbox", sa.Column("leased_until", sa.DateTime(timezone=True)))
    op.add_column(
        "mailbox",
        sa.Column("failures", sa.Integer(), server_default=sa.text("0"), nullable=False),
    )
    op.add_column("mailbox", sa.Column("stuck_remote_id", sa.String(64)))
    op.add_column(
        "mailbox",
        sa.Column("stuck_tries", sa.Integer(), server_default=sa.text("0"), nullable=False),
    )
    op.create_check_constraint(
        op.f("ck_mailbox_intake_team"),
        "mailbox",
        "NOT intake OR (space_id IS NOT NULL AND intake_since IS NOT NULL)",
    )
    op.create_check_constraint(
        op.f("ck_mailbox_poll_counts"), "mailbox", "failures >= 0 AND stuck_tries >= 0"
    )
    op.create_index(
        "ix_mailbox_next_poll_at",
        "mailbox",
        ["next_poll_at"],
        postgresql_where=sa.text("intake"),
    )
    op.create_index(
        "ix_mail_ref_mailbox_id_message_id_hash",
        "mail_ref",
        ["mailbox_id", "message_id_hash"],
        postgresql_where=sa.text("message_id_row IS NOT NULL"),
    )
    op.create_index(
        "ix_mail_ref_mailbox_id_created_at",
        "mail_ref",
        ["mailbox_id", "created_at"],
        postgresql_where=sa.text("ticket_id IS NOT NULL"),
    )


def downgrade() -> None:
    op.drop_index("ix_mail_ref_mailbox_id_created_at", table_name="mail_ref")
    op.drop_index("ix_mail_ref_mailbox_id_message_id_hash", table_name="mail_ref")
    op.drop_index("ix_mailbox_next_poll_at", table_name="mailbox")
    op.drop_constraint(op.f("ck_mailbox_poll_counts"), "mailbox", type_="check")
    op.drop_constraint(op.f("ck_mailbox_intake_team"), "mailbox", type_="check")
    for name in (
        "stuck_tries",
        "stuck_remote_id",
        "failures",
        "leased_until",
        "next_poll_at",
        "last_polled_at",
        "poll_cursor",
        "intake_since",
        "intake",
    ):
        op.drop_column("mailbox", name)
