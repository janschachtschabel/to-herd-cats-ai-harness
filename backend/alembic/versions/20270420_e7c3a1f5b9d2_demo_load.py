"""demo load (plan Schlusspaket Task 3, decisions 4 to 8).

- `demo_load`: one row per organisation (`uq_demo_load_org`): whether an owner loaded
  the demo from the administration, its state, step, code, the backup's archive before
  it and whether agents were made. Kept (`core/retention.py`).

Expand only: a new table.

Revision ID: e7c3a1f5b9d2
Revises: c5e7a9b1d3f6
Create Date: 2027-04-20 09:00:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "e7c3a1f5b9d2"
down_revision: str | None = "c5e7a9b1d3f6"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "demo_load",
        sa.Column("state", sa.String(length=16), nullable=False),
        sa.Column("step", sa.String(length=32), nullable=False),
        sa.Column("requested_by", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("finished_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("error_code", sa.String(length=64), nullable=True),
        sa.Column("archive", sa.String(length=120), nullable=True),
        sa.Column("agents", sa.String(length=16), nullable=True),
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("org_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.CheckConstraint(
            "state IN ('running', 'done', 'failed')", name=op.f("ck_demo_load_state")
        ),
        sa.CheckConstraint("agents IN ('made', 'skipped')", name=op.f("ck_demo_load_agents")),
        sa.ForeignKeyConstraint(
            ["org_id"],
            ["organization.id"],
            name=op.f("fk_demo_load_org_id_organization"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["requested_by"], ["app_user.id"], name=op.f("fk_demo_load_requested_by_app_user")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_demo_load")),
        sa.UniqueConstraint("org_id", name="uq_demo_load_org"),
    )
    op.create_index(op.f("ix_demo_load_org_id"), "demo_load", ["org_id"], unique=False)


def downgrade() -> None:
    op.drop_index(op.f("ix_demo_load_org_id"), table_name="demo_load")
    op.drop_table("demo_load")
