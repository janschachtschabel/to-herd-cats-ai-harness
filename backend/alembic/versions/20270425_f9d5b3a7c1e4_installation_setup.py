"""installation setup (plan Einrichtungsassistent, decisions 1 to 3).

- `installation_setup`: one row (`id = 1`), the nonce the setup code is derived from
  (16 bytes; `uuid_send(gen_random_uuid())`, 122 bits from the server's strong random
  source, so the offline rendering needs no bytes literal) and `completed_at`. The row
  is inserted here, completed at once when a person exists: an installation of 1.0.0
  or 1.1.0 with people is closed by this migration. No `org_id`: the row belongs to the
  installation before any organisation exists. Kept (`core/retention.py`).

Expand only: a new table and its row. An older process ignores it; going below this
revision drops it.

Revision ID: f9d5b3a7c1e4
Revises: e7c3a1f5b9d2
Create Date: 2027-04-25 09:00:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "f9d5b3a7c1e4"
down_revision: str | None = "e7c3a1f5b9d2"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "installation_setup",
        sa.Column("id", sa.SmallInteger(), autoincrement=False, nullable=False),
        sa.Column("nonce", sa.LargeBinary(), nullable=False),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint("id = 1", name=op.f("ck_installation_setup_one_row")),
        sa.CheckConstraint(
            "octet_length(nonce) = 16", name=op.f("ck_installation_setup_nonce_length")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_installation_setup")),
    )
    op.execute(
        "INSERT INTO installation_setup (id, nonce, completed_at)"
        " SELECT 1, uuid_send(gen_random_uuid()),"
        " CASE WHEN EXISTS (SELECT 1 FROM app_user) THEN now() END"
    )


def downgrade() -> None:
    op.drop_table("installation_setup")
