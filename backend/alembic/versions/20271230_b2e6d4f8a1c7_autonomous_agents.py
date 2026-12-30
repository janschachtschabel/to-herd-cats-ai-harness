"""agents that work on their own (Jan, 30 Dec 2026).

- `agent.autonomous`: its tools inside the app ask for no release because an event
  woke the run or because it read an e-mail (false: as before).
- `automation.event_type` admits `message.posted`; `automation.filter_conversation_id`:
  the one channel such a rule listens to (NULL: every channel of its space).
- What was set for a tool holds for its new sibling: an agent's entry for `update_page`
  is taken over for `create_page`, and an AI chat whose channels are off does not read
  them (`read_channel`).

This migration only widens: a constant default, a nullable column, and an event type
check that admits every value the old one did (`contract_of`). The previous release
lists a rule of the new type with an error: make such rules only once every process
runs the new release.

Revision ID: b2e6d4f8a1c7
Revises: a7c1e5d9f3b8
Create Date: 2027-12-30 09:00:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "b2e6d4f8a1c7"
down_revision: str | None = "a7c1e5d9f3b8"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None
contract_of = "a7c1e5d9f3b8"

_BEFORE = (
    "'page.published', 'ticket.created', 'attachment.uploaded', 'page.review_due', "
    "'page.changed', 'calendar.changed', 'mail.received'"
)
_NEW = "'message.posted'"
FILTER = f"filter_conversation_id IS NULL OR event_type = {_NEW}"


def _event_type(values: str) -> None:
    op.drop_constraint(op.f("ck_automation_event_type"), "automation", type_="check")
    op.create_check_constraint(
        op.f("ck_automation_event_type"), "automation", f"event_type IN ({values})"
    )


def upgrade() -> None:
    op.add_column(
        "agent",
        sa.Column("autonomous", sa.Boolean(), server_default=sa.text("false"), nullable=False),
    )
    op.add_column("automation", sa.Column("filter_conversation_id", postgresql.UUID(as_uuid=True)))
    op.create_check_constraint(op.f("ck_automation_filter_conversation"), "automation", FILTER)
    _event_type(f"{_BEFORE}, {_NEW}")
    op.execute(
        "INSERT INTO agent_tool (org_id, agent_id, tool, policy)"
        " SELECT org_id, agent_id, 'create_page', policy FROM agent_tool"
        " WHERE tool = 'update_page' ON CONFLICT DO NOTHING"
    )
    op.execute(
        "INSERT INTO agent_tool (org_id, agent_id, tool, policy)"
        " SELECT t.org_id, t.agent_id, 'read_channel', t.policy FROM agent_tool t"
        " JOIN agent a ON a.id = t.agent_id AND a.assistant"
        " WHERE t.tool = 'post_message' AND t.policy = 'block' ON CONFLICT DO NOTHING"
    )


def downgrade() -> None:
    # Constants only.
    op.execute(
        "DELETE FROM agent_tool WHERE tool IN "
        "('create_page', 'read_channel', 'list_automations', 'create_automation')"
    )
    # What the release before gives a personal agent at most.
    op.execute("UPDATE agent SET level = LEAST(level, 2) WHERE owner_user_id IS NOT NULL")
    op.execute(f"DELETE FROM automation WHERE event_type = {_NEW}")  # noqa: S608
    _event_type(_BEFORE)
    op.drop_constraint(op.f("ck_automation_filter_conversation"), "automation", type_="check")
    op.drop_column("automation", "filter_conversation_id")
    op.drop_column("agent", "autonomous")
