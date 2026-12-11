"""m11 intake fixes (review of M11 task 15b, R15b-1 and R15b-7).

- `ix_mail_ref_mailbox_id_created_at_message` (refs of messages, by mailbox and time):
  the intake's hourly cap counts the mail messages it posted as replies besides its
  tickets (R15b-1; the tickets' refs keep `ix_mail_ref_mailbox_id_created_at`).
- `mailbox.poll_skipped`: the remote ids of the open batch the intake skipped (at most
  a batch, 50), forgotten when the cursor moves (R15b-7).

Expand only: an index and a column with a default on tables no release has.

Revision ID: e5b1c7d3f9a2
Revises: c2e8a4f6b9d3
Create Date: 2027-04-03 09:00:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "e5b1c7d3f9a2"
down_revision: str | None = "c2e8a4f6b9d3"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "mailbox",
        sa.Column(
            "poll_skipped",
            postgresql.JSONB(),
            server_default=sa.text("'[]'::jsonb"),
            nullable=False,
        ),
    )
    op.create_check_constraint(
        op.f("ck_mailbox_poll_skipped"),
        "mailbox",
        "jsonb_typeof(poll_skipped) = 'array' AND jsonb_array_length(poll_skipped) <= 50",
    )
    op.create_index(
        "ix_mail_ref_mailbox_id_created_at_message",
        "mail_ref",
        ["mailbox_id", "created_at"],
        postgresql_where=sa.text("message_id_row IS NOT NULL"),
    )


def downgrade() -> None:
    op.drop_index("ix_mail_ref_mailbox_id_created_at_message", table_name="mail_ref")
    op.drop_constraint(op.f("ck_mailbox_poll_skipped"), "mailbox", type_="check")
    op.drop_column("mailbox", "poll_skipped")
