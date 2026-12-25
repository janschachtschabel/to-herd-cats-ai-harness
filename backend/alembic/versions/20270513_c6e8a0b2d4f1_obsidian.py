"""obsidian (spec 2026-12-25-obsidian).

`page.properties`: a note's further properties, YAML as written. `attachment.vault_path`:
where a file lies in the vault that brought it. `obsidian_connection`: a person's key for one space's vault, and
the organisation's switch for it.

Expand only: new columns with constant defaults (no rewrite).

Revision ID: c6e8a0b2d4f1
Revises: a4c6e8b0d2f7
Create Date: 2027-05-13 09:00:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "c6e8a0b2d4f1"
down_revision: str | None = "a4c6e8b0d2f7"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("page", sa.Column("properties", sa.Text(), server_default="", nullable=False))
    op.add_column("attachment", sa.Column("vault_path", sa.String(1000)))
    op.add_column(
        "integration_setting",
        sa.Column(
            "obsidian_enabled", sa.Boolean(), server_default=sa.text("false"), nullable=False
        ),
    )
    op.create_table(
        "obsidian_connection",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("org_id", sa.UUID(), nullable=False),
        sa.Column("user_id", sa.UUID(), nullable=False),
        sa.Column("space_id", sa.UUID(), nullable=False),
        sa.Column("name", sa.String(100), nullable=False),
        sa.Column("token_hash", sa.LargeBinary(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("last_used_at", sa.DateTime(timezone=True)),
        sa.Column("revoked_at", sa.DateTime(timezone=True)),
        sa.CheckConstraint(
            "octet_length(token_hash) = 32", name=op.f("ck_obsidian_connection_token_hash")
        ),
        sa.ForeignKeyConstraint(
            ["org_id"],
            ["organization.id"],
            name=op.f("fk_obsidian_connection_org_id_organization"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["app_user.id"],
            name=op.f("fk_obsidian_connection_user_id_app_user"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["space_id"],
            ["space.id"],
            name=op.f("fk_obsidian_connection_space_id_space"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_obsidian_connection")),
        sa.UniqueConstraint("token_hash", name=op.f("uq_obsidian_connection_token_hash")),
    )
    for column in ("org_id", "user_id", "space_id"):
        op.create_index(op.f(f"ix_obsidian_connection_{column}"), "obsidian_connection", [column])


def downgrade() -> None:
    op.drop_table("obsidian_connection")
    op.drop_column("integration_setting", "obsidian_enabled")
    op.drop_column("attachment", "vault_path")
    op.drop_column("page", "properties")
