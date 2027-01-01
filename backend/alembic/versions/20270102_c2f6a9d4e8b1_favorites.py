"""Favourites: pages and tickets a person keeps at hand (spec
2027-01-01-schnellzugriff-design.md). A new table, nothing else.

Revision ID: c2f6a9d4e8b1
Revises: b7d2f4a8c6e1
Create Date: 2027-01-02 09:00:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "c2f6a9d4e8b1"
down_revision: str | None = "b7d2f4a8c6e1"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def _gone_with(column: str, table: str) -> sa.ForeignKeyConstraint:
    name = op.f(f"fk_favorite_{column}_{table}")
    return sa.ForeignKeyConstraint([column], [f"{table}.id"], name=name, ondelete="CASCADE")


def upgrade() -> None:
    op.create_table(
        "favorite",
        sa.Column("user_id", sa.UUID(), nullable=False),
        sa.Column("page_id", sa.UUID(), nullable=True),
        sa.Column("ticket_id", sa.UUID(), nullable=True),
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("org_id", sa.UUID(), nullable=False),
        sa.CheckConstraint("num_nonnulls(page_id, ticket_id) = 1", name=op.f("ck_favorite_target")),
        _gone_with("user_id", "app_user"),
        _gone_with("page_id", "page"),
        _gone_with("ticket_id", "work_item"),
        _gone_with("org_id", "organization"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_favorite")),
        sa.UniqueConstraint("user_id", "page_id", name=op.f("uq_favorite_user_id_page_id")),
        sa.UniqueConstraint("user_id", "ticket_id", name=op.f("uq_favorite_user_id_ticket_id")),
    )
    op.create_index(op.f("ix_favorite_org_id"), "favorite", ["org_id"])
    op.create_index("ix_favorite_page_id", "favorite", ["page_id"])
    op.create_index("ix_favorite_ticket_id", "favorite", ["ticket_id"])


def downgrade() -> None:
    op.drop_table("favorite")
