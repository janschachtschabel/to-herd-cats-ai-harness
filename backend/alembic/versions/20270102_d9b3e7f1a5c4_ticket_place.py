"""Cards ordered by hand within a column of the board (spec
2027-01-01-ticket-neben-dem-board-design.md). A new table, nothing else.

Revision ID: d9b3e7f1a5c4
Revises: c2f6a9d4e8b1
Create Date: 2027-01-02 11:00:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "d9b3e7f1a5c4"
down_revision: str | None = "c2f6a9d4e8b1"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "ticket_place",
        sa.Column("ticket_id", sa.UUID(), nullable=False),
        sa.Column("rank", sa.Double(), nullable=False),
        sa.Column("since", sa.DateTime(timezone=True), nullable=False),
        sa.Column("org_id", sa.UUID(), nullable=False),
        sa.CheckConstraint("rank > 0", name=op.f("ck_ticket_place_rank")),
        sa.ForeignKeyConstraint(
            ["org_id"],
            ["organization.id"],
            name=op.f("fk_ticket_place_org_id_organization"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("ticket_id", name=op.f("pk_ticket_place")),
    )
    op.create_index(op.f("ix_ticket_place_org_id"), "ticket_place", ["org_id"])


def downgrade() -> None:
    op.drop_table("ticket_place")
