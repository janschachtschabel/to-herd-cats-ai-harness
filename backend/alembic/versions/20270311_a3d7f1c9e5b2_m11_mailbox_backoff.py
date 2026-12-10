"""m11 mailbox backoff (plan M11 task 12, decision 13): a mailbox's provider calls held
back for a while.

- `mailbox.timeouts`: the provider calls that timed out in a row (0 after any other
  outcome);
- `mailbox.not_before`: no provider call before this moment (three timeouts in a row:
  a minute; a provider that asked to wait: as long as it asked).

Both are written by `mail/backoff.py` in short transactions of their own and never
raise `mailbox.version`. Columns on a table no release has: nothing released reads or
writes `mailbox`.

Revision ID: a3d7f1c9e5b2
Revises: f2a6c8e4b1d7
Create Date: 2027-03-11 09:00:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "a3d7f1c9e5b2"
down_revision: str | None = "f2a6c8e4b1d7"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "mailbox",
        sa.Column("timeouts", sa.Integer(), server_default=sa.text("0"), nullable=False),
    )
    op.add_column("mailbox", sa.Column("not_before", sa.DateTime(timezone=True), nullable=True))
    op.create_check_constraint(op.f("ck_mailbox_timeouts"), "mailbox", "timeouts >= 0")


def downgrade() -> None:
    op.drop_constraint(op.f("ck_mailbox_timeouts"), "mailbox", type_="check")
    op.drop_column("mailbox", "not_before")
    op.drop_column("mailbox", "timeouts")
