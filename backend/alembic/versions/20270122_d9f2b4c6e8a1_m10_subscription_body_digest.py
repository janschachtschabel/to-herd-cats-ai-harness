"""m10 subscription body digest (module review M10a, B-6): `calendar_subscription.
body_sha256`, the SHA-256 of the last body a fetch wrote whole. An answer with the
same body (many servers send no ETag) is `unchanged`: neither parsed nor written.

Expand only: one nullable column. The previous release (1.0.0) never names it.

Revision ID: d9f2b4c6e8a1
Revises: c8e1f5a3d7b2
Create Date: 2027-01-22 09:00:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "d9f2b4c6e8a1"
down_revision: str | None = "c8e1f5a3d7b2"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "calendar_subscription", sa.Column("body_sha256", sa.LargeBinary(), nullable=True)
    )
    op.create_check_constraint(
        op.f("ck_calendar_subscription_body_sha256"),
        "calendar_subscription",
        "octet_length(body_sha256) = 32",
    )


def downgrade() -> None:
    op.drop_constraint(
        op.f("ck_calendar_subscription_body_sha256"), "calendar_subscription", type_="check"
    )
    op.drop_column("calendar_subscription", "body_sha256")
