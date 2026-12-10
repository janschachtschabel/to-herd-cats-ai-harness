"""m11 drive walk (plan M11 task 5, decision 9): what the walk of a linked folder found.

- `drive_link.folder_ids`: the folder and the folders below it the last walk found
  (a JSON array of 1 to 200 Drive ids, the folder itself first), only on a folder's
  link and only once walked (check `walk`);
- `drive_link.walked_at`: when that walk ended (set exactly with `folder_ids`);
- `drive_link.walk_truncated`: the walk stopped at its budget (calls, time, 200 folders
  or 5 levels) with more to find.

Read by the Drive search (folders below a linked folder), never walked by it. Columns
on a table no release has: nothing released reads or writes `drive_link`.

Revision ID: f2a6c8e4b1d7
Revises: e8b4d2f6a9c1
Create Date: 2027-03-10 09:00:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "f2a6c8e4b1d7"
down_revision: str | None = "e8b4d2f6a9c1"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

WALK = (
    "(folder_ids IS NULL AND walked_at IS NULL) OR (is_folder AND walked_at IS NOT NULL AND "
    "CASE WHEN jsonb_typeof(folder_ids) = 'array' "
    "THEN jsonb_array_length(folder_ids) BETWEEN 1 AND 200 ELSE false END)"
)


def upgrade() -> None:
    op.add_column("drive_link", sa.Column("folder_ids", postgresql.JSONB(), nullable=True))
    op.add_column(
        "drive_link", sa.Column("walked_at", sa.DateTime(timezone=True), nullable=True)
    )
    op.add_column(
        "drive_link",
        sa.Column(
            "walk_truncated", sa.Boolean(), server_default=sa.text("false"), nullable=False
        ),
    )
    op.create_check_constraint(op.f("ck_drive_link_walk"), "drive_link", WALK)


def downgrade() -> None:
    op.drop_constraint(op.f("ck_drive_link_walk"), "drive_link", type_="check")
    op.drop_column("drive_link", "walk_truncated")
    op.drop_column("drive_link", "walked_at")
    op.drop_column("drive_link", "folder_ids")
