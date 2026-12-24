"""people profiles and a space's files (Jan, 24 Dec 2026).

`app_user.position`, `.introduction` (empty until the person writes them) and
`.photo_tag`; `person_photo`, one small picture a person. `space_files_page`, the page
that takes a space's loose files, and the index for a space's files, newest first.

Expand only: new columns with constant defaults (no rewrite), new tables, an index.

Revision ID: a4c6e8b0d2f7
Revises: f2b4d6a8c1e3
Create Date: 2027-05-06 09:00:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "a4c6e8b0d2f7"
down_revision: str | None = "f2b4d6a8c1e3"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "app_user", sa.Column("position", sa.String(120), server_default="", nullable=False)
    )
    op.add_column(
        "app_user", sa.Column("introduction", sa.String(2000), server_default="", nullable=False)
    )
    op.add_column("app_user", sa.Column("photo_tag", sa.String(16)))
    op.create_table(
        "person_photo",
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("data", sa.LargeBinary(), nullable=False),
        sa.Column("org_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["app_user.id"],
            name=op.f("fk_person_photo_user_id_app_user"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["org_id"],
            ["organization.id"],
            name=op.f("fk_person_photo_org_id_organization"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("user_id", name=op.f("pk_person_photo")),
    )
    op.create_index(op.f("ix_person_photo_org_id"), "person_photo", ["org_id"])
    op.create_table(
        "space_files_page",
        sa.Column("space_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("page_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("org_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["space_id"],
            ["space.id"],
            name=op.f("fk_space_files_page_space_id_space"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["page_id"],
            ["page.id"],
            name=op.f("fk_space_files_page_page_id_page"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["org_id"],
            ["organization.id"],
            name=op.f("fk_space_files_page_org_id_organization"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("space_id", name=op.f("pk_space_files_page")),
    )
    op.create_index(op.f("ix_space_files_page_page_id"), "space_files_page", ["page_id"])
    op.create_index(op.f("ix_space_files_page_org_id"), "space_files_page", ["org_id"])
    op.create_index("ix_attachment_space_id_id", "attachment", ["space_id", "id"])


def downgrade() -> None:
    op.drop_index("ix_attachment_space_id_id", "attachment")
    op.drop_table("space_files_page")
    op.drop_table("person_photo")
    op.drop_column("app_user", "photo_tag")
    op.drop_column("app_user", "introduction")
    op.drop_column("app_user", "position")
