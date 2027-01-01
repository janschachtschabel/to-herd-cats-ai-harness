"""making Word and Excel files: what an administrator had forbidden stays forbidden.

Data only, and only ever tighter:

- `create_document` and `create_spreadsheet` put something new into a space, as
  `update_page`, `create_page` and `propose_new_page` do. An agent's entries for them are
  the strictest of its entries for those.
- The AI chat's entries are its areas, where "ask" puts `confirm` on the writing tools and
  leaves the proposing ones free: only a block carries over (the area is off or read only).
- An agent that keeps a wiki gets neither: `wiki_care` gives it the tools for pages alone.

Nothing to undo: the release before knows neither tool, and an entry left behind opens
nothing.

Revision ID: b7d2f4a8c6e1
Revises: a3e7c1f9b5d2
Create Date: 2027-01-01 17:00:00.000000
"""

from collections.abc import Sequence

from alembic import op

revision: str = "b7d2f4a8c6e1"
down_revision: str | None = "a3e7c1f9b5d2"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute(
        "INSERT INTO agent_tool (org_id, agent_id, tool, policy)"
        " SELECT was.org_id, was.agent_id, new.tool, was.policy FROM ("
        "SELECT t.org_id, t.agent_id,"
        " CASE WHEN bool_or(t.policy = 'block') THEN 'block' ELSE 'confirm' END policy"
        " FROM agent_tool t JOIN agent a ON a.id = t.agent_id"
        " WHERE t.tool IN ('update_page', 'create_page', 'propose_new_page')"
        " AND (t.policy = 'block' OR (t.policy = 'confirm' AND NOT a.assistant))"
        " GROUP BY t.org_id, t.agent_id) was"
        " CROSS JOIN (VALUES ('create_document'), ('create_spreadsheet')) new (tool)"
        " ON CONFLICT (agent_id, tool) DO UPDATE SET policy = EXCLUDED.policy"
    )
    op.execute(
        "INSERT INTO agent_tool (org_id, agent_id, tool, policy)"
        " SELECT DISTINCT c.org_id, c.agent_id, new.tool, 'block' FROM wiki_care c"
        " CROSS JOIN (VALUES ('create_document'), ('create_spreadsheet')) new (tool)"
        " ON CONFLICT (agent_id, tool) DO UPDATE SET policy = EXCLUDED.policy"
    )


def downgrade() -> None:
    pass
