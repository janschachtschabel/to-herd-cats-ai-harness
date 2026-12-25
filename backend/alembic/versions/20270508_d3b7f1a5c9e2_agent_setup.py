"""setting up agents (Jan, 25 Dec 2026).

- `agent.reads_open_spaces`: whether the agent reads every open space (as before) or
  only the spaces it is a member of.
- `automation.watch_space_id`: the space an event rule listens to when it reports into
  its owner's direct message with the agent (NULL: the space of its place).
- `automation.event_type` admits `page.changed`, `calendar.changed` and
  `mail.received`.

This migration only widens: a constant default, a nullable column, and an event type
check that admits every value the old one did (`contract_of`). The previous release
reads no rule of a new type (it asks for the types it knows); it lists one with an
error, so make such rules only once every process runs the new release.

Revision ID: d3b7f1a5c9e2
Revises: c8d2f6a1e4b9
Create Date: 2027-05-08 09:00:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "d3b7f1a5c9e2"
down_revision: str | None = "c8d2f6a1e4b9"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None
contract_of = "a4c6e8b0d2f7"

_BEFORE = "'page.published', 'ticket.created', 'attachment.uploaded', 'page.review_due'"
_NEW = "'page.changed', 'calendar.changed', 'mail.received'"
WATCH = "watch_space_id IS NULL OR kind = 'event'"


def _event_type(values: str) -> None:
    op.drop_constraint(op.f("ck_automation_event_type"), "automation", type_="check")
    op.create_check_constraint(
        op.f("ck_automation_event_type"), "automation", f"event_type IN ({values})"
    )


def upgrade() -> None:
    op.add_column(
        "agent",
        sa.Column(
            "reads_open_spaces", sa.Boolean(), server_default=sa.text("true"), nullable=False
        ),
    )
    op.add_column("automation", sa.Column("watch_space_id", postgresql.UUID(as_uuid=True)))
    op.create_foreign_key(
        op.f("fk_automation_watch_space_id_space"),
        "automation",
        "space",
        ["watch_space_id"],
        ["id"],
        ondelete="CASCADE",
    )
    op.create_check_constraint(op.f("ck_automation_watch_space"), "automation", WATCH)
    _event_type(f"{_BEFORE}, {_NEW}")


def downgrade() -> None:
    # Constants only.
    op.execute(
        f"DELETE FROM automation WHERE event_type IN ({_NEW}) OR watch_space_id IS NOT NULL"  # noqa: S608
    )
    _event_type(_BEFORE)
    op.drop_constraint(op.f("ck_automation_watch_space"), "automation", type_="check")
    op.drop_constraint(op.f("fk_automation_watch_space_id_space"), "automation", type_="foreignkey")
    op.drop_column("automation", "watch_space_id")
    op.drop_column("agent", "reads_open_spaces")
