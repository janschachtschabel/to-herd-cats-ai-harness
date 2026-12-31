"""what an administrator had forbidden in 1.4.0 stays forbidden (joint review, C1 and C2).

Data only, and only ever tighter:

- `create_page` is a new way to a new page. An agent's entry for it is the strictest of its
  entries for `update_page` and `propose_new_page` (`b2e6d4f8a1c7` looked at the first
  alone) and of the one it has.
- An AI chat with a reading tool blocked, which is how an area that is switched off is
  stored, does not get the new area of whiteboards by itself. A chat at the defaults, or
  one that asks or only reads somewhere, blocks no reading tool and gets it as announced.

Nothing to undo: the release before knows none of these tools, and an entry left behind
opens nothing.

Revision ID: d4b8f2a6c1e3
Revises: e8c4a2f6d1b3
Create Date: 2027-12-31 14:00:00.000000
"""

from collections.abc import Sequence

from alembic import op

revision: str = "d4b8f2a6c1e3"
down_revision: str | None = "e8c4a2f6d1b3"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute(
        "INSERT INTO agent_tool (org_id, agent_id, tool, policy)"
        " SELECT org_id, agent_id, 'create_page',"
        " CASE WHEN bool_or(policy = 'block') THEN 'block' ELSE 'confirm' END"
        " FROM agent_tool"
        " WHERE tool IN ('create_page', 'update_page', 'propose_new_page') AND policy <> 'allow'"
        " GROUP BY org_id, agent_id"
        " ON CONFLICT (agent_id, tool) DO UPDATE SET policy = EXCLUDED.policy"
    )
    op.execute(
        "INSERT INTO agent_tool (org_id, agent_id, tool, policy)"
        " SELECT a.org_id, a.id, new.tool, 'block' FROM agent a"
        " CROSS JOIN (VALUES ('list_boards'), ('read_board'), ('suggest_board_notes')) new (tool)"
        " WHERE a.assistant AND EXISTS (SELECT 1 FROM agent_tool t WHERE t.agent_id = a.id"
        " AND t.policy = 'block' AND t.tool IN ('search', 'read_page', 'read_attachment',"
        " 'list_tree', 'list_versions', 'read_ticket', 'search_tickets', 'list_calendars',"
        " 'list_events', 'read_event', 'find_free_time', 'search_mail', 'read_mail',"
        " 'list_drive_links', 'search_drive', 'read_drive_file', 'read_channel', 'list_agents'))"
        " ON CONFLICT (agent_id, tool) DO UPDATE SET policy = EXCLUDED.policy"
    )


def downgrade() -> None:
    pass
