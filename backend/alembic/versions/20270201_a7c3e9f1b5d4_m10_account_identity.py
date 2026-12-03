"""m10 account identity (plan M10 task 14, review of task 13c): the account a linked
calendar's access reached first.

- `calendar_account.identity_digest` (nullable): the keyed digest (HMAC-SHA-256 under
  a key derived from `HERD_SECRET_KEY`, 32 bytes, `ck_calendar_account_identity_digest`)
  of the provider's id of the account, never the id or address itself; a new consent
  with another account is refused (`sync/identity.py`).

This migration only adds a nullable column and its check; the previous release
(1.0.0) knows no calendar accounts.

Revision ID: a7c3e9f1b5d4
Revises: f4b8d2e6a1c9
Create Date: 2027-02-01 09:00:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "a7c3e9f1b5d4"
down_revision: str | None = "f4b8d2e6a1c9"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("calendar_account", sa.Column("identity_digest", sa.LargeBinary(), nullable=True))
    op.create_check_constraint(
        op.f("ck_calendar_account_identity_digest"),
        "calendar_account",
        "identity_digest IS NULL OR octet_length(identity_digest) = 32",
    )


def downgrade() -> None:
    op.drop_constraint(
        op.f("ck_calendar_account_identity_digest"), "calendar_account", type_="check"
    )
    op.drop_column("calendar_account", "identity_digest")
