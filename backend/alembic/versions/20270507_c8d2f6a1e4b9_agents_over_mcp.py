"""commissioning AI members over MCP (Jan, 25 Dec 2026).

`mcp_setting.agents_enabled`, off until an admin switches it on; `run.token_id`, the
access token whose `/mcp` call began a run (no foreign key: tokens are revoked, never
deleted).

Expand only: a new column with a constant default and a nullable one (no rewrite).

Revision ID: c8d2f6a1e4b9
Revises: a4c6e8b0d2f7
Create Date: 2027-05-07 09:00:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "c8d2f6a1e4b9"
down_revision: str | None = "a4c6e8b0d2f7"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "mcp_setting",
        sa.Column("agents_enabled", sa.Boolean(), server_default=sa.text("false"), nullable=False),
    )
    op.add_column("run", sa.Column("token_id", postgresql.UUID(as_uuid=True)))


def downgrade() -> None:
    op.drop_column("run", "token_id")
    op.drop_column("mcp_setting", "agents_enabled")
