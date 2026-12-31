"""which agent keeps a space's wiki (design 2026-12-30-okf-und-ki-wikis-design.md, part B).

Expand only: a new table.

Revision ID: f1b5d9a3c7e6
Revises: c9e3f7a1d5b2
Create Date: 2027-12-30 23:30:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "f1b5d9a3c7e6"
down_revision: str | None = "c9e3f7a1d5b2"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "wiki_care",
        sa.Column("space_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("agent_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("org_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["space_id"], ["space.id"], name=op.f("fk_wiki_care_space_id_space"), ondelete="CASCADE"
        ),
        sa.ForeignKeyConstraint(
            ["agent_id"], ["agent.id"], name=op.f("fk_wiki_care_agent_id_agent"), ondelete="CASCADE"
        ),
        sa.ForeignKeyConstraint(
            ["org_id"],
            ["organization.id"],
            name=op.f("fk_wiki_care_org_id_organization"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("space_id", name=op.f("pk_wiki_care")),
    )
    op.create_index(op.f("ix_wiki_care_agent_id"), "wiki_care", ["agent_id"])
    op.create_index(op.f("ix_wiki_care_org_id"), "wiki_care", ["org_id"])


def downgrade() -> None:
    op.drop_table("wiki_care")
