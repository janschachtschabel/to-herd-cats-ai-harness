"""teams (Jan, 25 Dec 2026; spec 2026-12-25-teams-design).

- `user_group.is_team`: the group is a team of the organisation.
- `space.team_id`: the team a space belongs to; never a personal space's. Deleting the
  team leaves the space without one.

Existing groups stay plain groups and no space gets a team. Expand only: the previous
release neither reads nor writes the two columns.

Revision ID: f3a5c7e9b1d4
Revises: d3b7f1a5c9e2
Create Date: 2027-05-24 09:00:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "f3a5c7e9b1d4"
down_revision: str | None = "d3b7f1a5c9e2"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "user_group",
        sa.Column("is_team", sa.Boolean(), server_default=sa.text("false"), nullable=False),
    )
    op.add_column("space", sa.Column("team_id", postgresql.UUID(as_uuid=True)))
    op.create_foreign_key(
        op.f("fk_space_team_id_user_group"),
        "space",
        "user_group",
        ["team_id"],
        ["id"],
        ondelete="SET NULL",
    )
    op.create_check_constraint(
        op.f("ck_space_personal_no_team"), "space", "kind <> 'personal' OR team_id IS NULL"
    )
    op.create_index(op.f("ix_space_team_id"), "space", ["team_id"])


def downgrade() -> None:
    op.drop_index(op.f("ix_space_team_id"), table_name="space")
    op.drop_constraint(op.f("ck_space_personal_no_team"), "space", type_="check")
    op.drop_constraint(op.f("fk_space_team_id_user_group"), "space", type_="foreignkey")
    op.drop_column("space", "team_id")
    op.drop_column("user_group", "is_team")
