"""Whiteboards: votes, stickers and pictures (spec 2027-01-01-whiteboard-ausbau-design.md).

New tables `board_vote` and `board_image`, and two more kinds of item. This migration only
widens: the check of the kinds is replaced in the same transaction by one that admits every
kind the old one admitted (`contract_of`, so `check_migrations` lets the drop pass). A process
of 1.5.0 cannot read a board that holds one of the new kinds while both run during a rollout.

Going below deletes stickers and pictures, which the former check does not admit.

Revision ID: a3e7c1f9b5d2
Revises: d4b8f2a6c1e3
Create Date: 2027-01-01 12:00:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "a3e7c1f9b5d2"
down_revision: str | None = "d4b8f2a6c1e3"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None
contract_of = "d4b8f2a6c1e3"

BEFORE = "'note', 'text', 'frame', 'connection'"
ADDED = "'sticker', 'image'"
SYMBOLS = "'up', 'down', 'star', 'heart', 'smile', 'party', 'think', 'surprised'"


def _kinds(kinds: str) -> None:
    op.drop_constraint(op.f("ck_board_item_kind"), "board_item", type_="check")
    op.create_check_constraint(op.f("ck_board_item_kind"), "board_item", f"kind IN ({kinds})")


def _of_item(table: str) -> list[sa.schema.SchemaItem]:
    return [
        sa.ForeignKeyConstraint(
            ["org_id"],
            ["organization.id"],
            name=op.f(f"fk_{table}_org_id_organization"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["item_id"],
            ["board_item.id"],
            name=op.f(f"fk_{table}_item_id_board_item"),
            ondelete="CASCADE",
        ),
    ]


def upgrade() -> None:
    _kinds(f"{BEFORE}, {ADDED}")
    op.create_table(
        "board_vote",
        sa.Column("item_id", sa.UUID(), nullable=False),
        sa.Column("user_id", sa.UUID(), nullable=False),
        sa.Column("symbol", sa.String(length=16), nullable=False),
        sa.Column("org_id", sa.UUID(), nullable=False),
        sa.CheckConstraint(f"symbol IN ({SYMBOLS})", name=op.f("ck_board_vote_symbol")),
        *_of_item("board_vote"),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["app_user.id"],
            name=op.f("fk_board_vote_user_id_app_user"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("item_id", "user_id", "symbol", name=op.f("pk_board_vote")),
    )
    op.create_index(op.f("ix_board_vote_org_id"), "board_vote", ["org_id"])
    op.create_index("ix_board_vote_user_id", "board_vote", ["user_id"])
    op.create_table(
        "board_image",
        sa.Column("item_id", sa.UUID(), nullable=False),
        sa.Column("data", sa.LargeBinary(), nullable=False),
        sa.Column("org_id", sa.UUID(), nullable=False),
        *_of_item("board_image"),
        sa.PrimaryKeyConstraint("item_id", name=op.f("pk_board_image")),
    )
    op.create_index(op.f("ix_board_image_org_id"), "board_image", ["org_id"])


def downgrade() -> None:
    op.drop_table("board_image")
    op.drop_table("board_vote")
    op.execute("DELETE FROM board_item WHERE kind IN ('sticker', 'image')")
    _kinds(BEFORE)
