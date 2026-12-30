"""Whiteboards (spec 2026-12-30-whiteboard-design.md): boards of a space, what lies on them,
and the organisation's switch (on where no row says otherwise). New tables only.

Revision ID: e8c4a2f6d1b3
Revises: a7c1e5d9f3b8
Create Date: 2027-06-01 09:00:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "e8c4a2f6d1b3"
down_revision: str | None = "a7c1e5d9f3b8"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "board_setting",
        sa.Column("org_id", sa.UUID(), nullable=False),
        sa.Column("enabled", sa.Boolean(), server_default=sa.text("true"), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(
            ["org_id"],
            ["organization.id"],
            name=op.f("fk_board_setting_org_id_organization"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("org_id", name=op.f("pk_board_setting")),
    )
    op.create_table(
        "board",
        sa.Column("space_id", sa.UUID(), nullable=False),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("no_ai", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("revision", sa.Integer(), nullable=False),
        sa.Column("created_by_type", sa.String(length=16), nullable=False),
        sa.Column("created_by_id", sa.UUID(), nullable=False),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("org_id", sa.UUID(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["org_id"],
            ["organization.id"],
            name=op.f("fk_board_org_id_organization"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["space_id"], ["space.id"], name=op.f("fk_board_space_id_space"), ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_board")),
    )
    op.create_index(
        "ix_board_deleted_at",
        "board",
        ["deleted_at"],
        unique=False,
        postgresql_where=sa.text("deleted_at IS NOT NULL"),
    )
    op.create_index(op.f("ix_board_org_id"), "board", ["org_id"], unique=False)
    op.create_index("ix_board_space_id", "board", ["space_id", "id"], unique=False)
    op.create_table(
        "board_item",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("board_id", sa.UUID(), nullable=False),
        sa.Column("kind", sa.String(length=16), nullable=False),
        sa.Column("text", sa.Text(), server_default="", nullable=False),
        sa.Column("color", sa.String(length=16), nullable=False),
        sa.Column("x", sa.Integer(), nullable=False),
        sa.Column("y", sa.Integer(), nullable=False),
        sa.Column("w", sa.Integer(), nullable=False),
        sa.Column("h", sa.Integer(), nullable=False),
        sa.Column("z", sa.Integer(), nullable=False),
        sa.Column("source_id", sa.UUID(), nullable=True),
        sa.Column("target_id", sa.UUID(), nullable=True),
        sa.Column("author_type", sa.String(length=16), nullable=False),
        sa.Column("author_id", sa.UUID(), nullable=False),
        sa.Column("run_id", sa.UUID(), nullable=True),
        sa.Column("suggested", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("revision", sa.Integer(), nullable=False),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("org_id", sa.UUID(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "(kind = 'connection') = (source_id IS NOT NULL AND target_id IS NOT NULL) AND (source_id IS NULL) = (target_id IS NULL)",
            name=op.f("ck_board_item_ends"),
        ),
        sa.CheckConstraint(
            "color IN ('yellow', 'green', 'blue', 'pink', 'orange', 'grey')",
            name=op.f("ck_board_item_color"),
        ),
        sa.CheckConstraint(
            "kind IN ('note', 'text', 'frame', 'connection')", name=op.f("ck_board_item_kind")
        ),
        sa.CheckConstraint("char_length(text) <= 2000", name=op.f("ck_board_item_text_length")),
        sa.CheckConstraint("source_id <> target_id", name=op.f("ck_board_item_not_itself")),
        sa.ForeignKeyConstraint(
            ["board_id", "source_id"],
            ["board_item.board_id", "board_item.id"],
            name="fk_board_item_source",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["board_id", "target_id"],
            ["board_item.board_id", "board_item.id"],
            name="fk_board_item_target",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["board_id"],
            ["board.id"],
            name=op.f("fk_board_item_board_id_board"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["org_id"],
            ["organization.id"],
            name=op.f("fk_board_item_org_id_organization"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_board_item")),
        sa.UniqueConstraint("board_id", "id", name=op.f("uq_board_item_board_id_id")),
    )
    op.create_index(
        "ix_board_item_deleted_at",
        "board_item",
        ["deleted_at"],
        unique=False,
        postgresql_where=sa.text("deleted_at IS NOT NULL"),
    )
    op.create_index(op.f("ix_board_item_org_id"), "board_item", ["org_id"], unique=False)
    op.create_index("uq_board_item_revision", "board_item", ["board_id", "revision"], unique=True)
    op.create_index("ix_board_item_source", "board_item", ["board_id", "source_id"], unique=False)
    op.create_index("ix_board_item_target", "board_item", ["board_id", "target_id"], unique=False)


def downgrade() -> None:
    op.drop_table("board_item")
    op.drop_table("board")
    op.drop_table("board_setting")
