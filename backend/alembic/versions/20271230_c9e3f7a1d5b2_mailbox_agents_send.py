"""mailboxes agents may send from without asking (Jan, 30 Dec 2026).

- `mailbox.agents_send`: who owns the mailbox (a team one's moderators) lets agents that
  work on their own (`agent.autonomous`) send from it without a release of each mail
  (default off). A personal one only while her agents may read it (`ai_access`).

Expand only: a column with a constant default and a check every stored row meets.

Revision ID: c9e3f7a1d5b2
Revises: b2e6d4f8a1c7
Create Date: 2027-12-30 21:30:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "c9e3f7a1d5b2"
down_revision: str | None = "b2e6d4f8a1c7"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

RULE = "NOT agents_send OR ai_access OR space_id IS NOT NULL"


def upgrade() -> None:
    op.add_column(
        "mailbox",
        sa.Column("agents_send", sa.Boolean(), server_default=sa.text("false"), nullable=False),
    )
    op.create_check_constraint(op.f("ck_mailbox_agents_send"), "mailbox", RULE)


def downgrade() -> None:
    op.drop_constraint(op.f("ck_mailbox_agents_send"), "mailbox", type_="check")
    op.drop_column("mailbox", "agents_send")
