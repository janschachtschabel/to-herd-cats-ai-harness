"""the AI chat for everyone (Jan, 25 Dec 2026; spec 2026-12-25-ki-chat-design.md).

- `agent.assistant`: the one built-in assistant of an organisation; it has no connection
  of its own (a run uses the asking person's assignment), so `internal_target` admits it.
- `conversation.chat` and `.title`: a chat is a DM of a person with the assistant, of
  which she may have many; the title is hers.
- `run.connection_id`: the connection a run of the assistant was queued for, so that the
  connection's limit of runs at once counts it (NULL: the agent's own).
- `run_ask`: an AI member asked from a chat, and the call that waits for its answer.

This migration only widens (`contract_of`): columns with constant defaults or nullable, a
check that admits every row the old one did, a new table. The previous release never
takes up a run of the assistant (it joins the agent's connection).

Revision ID: e5a9c3f7b1d4
Revises: d3b7f1a5c9e2
Create Date: 2027-05-27 09:00:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "e5a9c3f7b1d4"
down_revision: str | None = "d3b7f1a5c9e2"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None
contract_of = "a4c6e8b0d2f7"

_OWN = "(connection_id IS NOT NULL AND model IS NOT NULL)"
_UUID = postgresql.UUID(as_uuid=True)


def _target(rule: str) -> None:
    op.drop_constraint(op.f("ck_agent_internal_target"), "agent", type_="check")
    op.create_check_constraint(op.f("ck_agent_internal_target"), "agent", rule)


def upgrade() -> None:
    no = sa.text("false")
    op.add_column("agent", sa.Column("assistant", sa.Boolean(), server_default=no, nullable=False))
    _target(f"kind = 'external' OR assistant OR {_OWN}")
    op.create_check_constraint(
        op.f("ck_agent_assistant_fields"),
        "agent",
        "NOT assistant OR (kind = 'internal' AND owner_user_id IS NULL"
        " AND connection_id IS NULL AND model IS NULL)",
    )
    op.create_index(
        "uq_agent_assistant",
        "agent",
        ["org_id"],
        unique=True,
        postgresql_where=sa.text("assistant"),
    )
    op.add_column(
        "conversation", sa.Column("chat", sa.Boolean(), server_default=no, nullable=False)
    )
    op.add_column("conversation", sa.Column("title", sa.String(120)))
    op.create_check_constraint(
        op.f("ck_conversation_chat_fields"),
        "conversation",
        "(NOT chat OR kind = 'dm') AND (title IS NULL OR chat)",
    )
    op.add_column("run", sa.Column("connection_id", _UUID))
    op.create_foreign_key(
        op.f("fk_run_connection_id_ai_connection"),
        "run",
        "ai_connection",
        ["connection_id"],
        ["id"],
        ondelete="SET NULL",
    )
    op.create_index("ix_run_connection_id", "run", ["connection_id"])
    op.create_table(
        "run_ask",
        sa.Column("run_id", _UUID, nullable=False),
        sa.Column("step", sa.Integer(), nullable=False),
        sa.Column("call_id", sa.String(200), nullable=False),
        sa.Column("asked_run_id", _UUID),
        sa.Column("agent_id", _UUID, nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("org_id", _UUID, nullable=False),
        sa.ForeignKeyConstraint(
            ["org_id"],
            ["organization.id"],
            name=op.f("fk_run_ask_org_id_organization"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["run_id"], ["run.id"], name=op.f("fk_run_ask_run_id_run"), ondelete="CASCADE"
        ),
        sa.ForeignKeyConstraint(
            ["asked_run_id"],
            ["run.id"],
            name=op.f("fk_run_ask_asked_run_id_run"),
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("run_id", "step", "call_id", name=op.f("pk_run_ask")),
    )
    op.create_index("ix_run_ask_asked_run_id", "run_ask", ["asked_run_id"])
    op.create_index(op.f("ix_run_ask_org_id"), "run_ask", ["org_id"])


def downgrade() -> None:
    op.drop_table("run_ask")
    # The previous schema knows neither chats nor an agent without a connection: a DM of
    # the assistant's would stand there with nobody to answer.
    op.execute("DELETE FROM conversation WHERE chat")
    op.execute("DELETE FROM agent_tool WHERE agent_id IN (SELECT id FROM agent WHERE assistant)")
    op.execute("DELETE FROM agent WHERE assistant")
    op.drop_index("ix_run_connection_id", table_name="run")
    op.drop_constraint(op.f("fk_run_connection_id_ai_connection"), "run", type_="foreignkey")
    op.drop_column("run", "connection_id")
    op.drop_constraint(op.f("ck_conversation_chat_fields"), "conversation", type_="check")
    op.drop_column("conversation", "title")
    op.drop_column("conversation", "chat")
    op.drop_index("uq_agent_assistant", table_name="agent")
    op.drop_constraint(op.f("ck_agent_assistant_fields"), "agent", type_="check")
    _target(f"kind = 'external' OR {_OWN}")
    op.drop_column("agent", "assistant")
