"""m10 user time zone (plan M10 task 5, decision 9): a person's own IANA zone, or none.
The calendar reads it for the working hours of the free-slot search and the days of
all-day busy times; the profile shows and sets it.

Expand only: one nullable column. The previous release (1.0.0) never names it.

Revision ID: f3a9c1e5b7d2
Revises: e2c7a9f4b6d1
Create Date: 2027-01-18 09:00:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "f3a9c1e5b7d2"
down_revision: str | None = "e2c7a9f4b6d1"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("app_user", sa.Column("time_zone", sa.String(64), nullable=True))


def downgrade() -> None:
    op.drop_column("app_user", "time_zone")
