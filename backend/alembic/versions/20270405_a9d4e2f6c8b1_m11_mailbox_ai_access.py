"""m11 mailbox ai_access (plan M11 decision 19, task 18).

- `mailbox.ai_access`: the owner lets her agents read her personal mailbox (default
  off); never on a space's mailbox (`ck_mailbox_ai_access_personal`).

Expand only: a column with a default and a check on a table no release has.

Revision ID: a9d4e2f6c8b1
Revises: e5b1c7d3f9a2
Create Date: 2027-04-05 09:00:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "a9d4e2f6c8b1"
down_revision: str | None = "e5b1c7d3f9a2"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "mailbox",
        sa.Column("ai_access", sa.Boolean(), server_default=sa.text("false"), nullable=False),
    )
    op.create_check_constraint(
        op.f("ck_mailbox_ai_access_personal"), "mailbox", "NOT ai_access OR owner_id IS NOT NULL"
    )


def downgrade() -> None:
    op.drop_constraint(op.f("ck_mailbox_ai_access_personal"), "mailbox", type_="check")
    op.drop_column("mailbox", "ai_access")
