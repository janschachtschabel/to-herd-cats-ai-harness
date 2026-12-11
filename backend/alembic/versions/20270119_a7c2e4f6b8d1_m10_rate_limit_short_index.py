"""m10 rate limit short index (plan M10 task 5, review R5-5): a partial index on
`rate_limit_hit.hit_at` without the keys of a long window (`ratelimit.LONG`), so the
prune at every limiter check deletes the minute's stale hits without walking the hits
a ten-minute window still counts.

Expand only: one index. The previous release (1.0.0) never names it.

Revision ID: a7c2e4f6b8d1
Revises: f3a9c1e5b7d2
Create Date: 2027-01-19 09:00:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "a7c2e4f6b8d1"
down_revision: str | None = "f3a9c1e5b7d2"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_index(
        "ix_rate_limit_hit_short_hit_at",
        "rate_limit_hit",
        ["hit_at"],
        postgresql_where=sa.text("key NOT LIKE 'long:%'"),
    )


def downgrade() -> None:
    op.drop_index("ix_rate_limit_hit_short_hit_at", table_name="rate_limit_hit")
