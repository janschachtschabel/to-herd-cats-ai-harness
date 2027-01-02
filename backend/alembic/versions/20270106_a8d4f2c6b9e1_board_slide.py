"""A frame's place in the order in which a whiteboard's frames are played (Jan, 2 Jan 2027).

0 is what it was: row by row, as the frames lie. Expand only, with a default: the previous
release neither writes nor reads the column and plays the frames as they lie.

Revision ID: a8d4f2c6b9e1
Revises: f6c1b8d3e9a2
Create Date: 2027-01-06 09:00:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "a8d4f2c6b9e1"
down_revision: str | None = "f6c1b8d3e9a2"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("board_item", sa.Column("slide", sa.Integer, nullable=False, server_default="0"))


def downgrade() -> None:
    op.drop_column("board_item", "slide")
