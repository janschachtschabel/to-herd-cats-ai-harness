"""what a chat had read when it asked an AI member (`agents/told.py`).

`question_reads`: ids and marks beside the question's message, so that every run that is
given the question is judged by them, also once the chat is deleted. Expand only.

Revision ID: a7c1e5d9f3b8
Revises: e5a9c3f7b1d4
Create Date: 2027-05-28 09:00:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "a7c1e5d9f3b8"
down_revision: str | None = "e5a9c3f7b1d4"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

_UUID = postgresql.UUID(as_uuid=True)


def upgrade() -> None:
    op.create_table(
        "question_reads",
        sa.Column("message_id", _UUID, nullable=False),
        sa.Column("reads", postgresql.JSONB(), nullable=False),
        sa.Column("released", sa.Boolean(), nullable=False),
        sa.Column("org_id", _UUID, nullable=False),
        sa.ForeignKeyConstraint(
            ["org_id"],
            ["organization.id"],
            name=op.f("fk_question_reads_org_id_organization"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["message_id"],
            ["message.id"],
            name=op.f("fk_question_reads_message_id_message"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("message_id", name=op.f("pk_question_reads")),
    )
    op.create_index(op.f("ix_question_reads_org_id"), "question_reads", ["org_id"])


def downgrade() -> None:
    op.drop_table("question_reads")
