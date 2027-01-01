"""What an administrator had forbidden in 1.5.0 holds for the tools that make Word and Excel
files too, and only that (migration `b7d2f4a8c6e1`)."""

import uuid

import pytest
from alembic import command
from sqlalchemy import text
from sqlalchemy.engine import Connection

from app.core.migrations import alembic_config
from app.modules.agents.repository import AgentRepository
from app.modules.assistant.areas import DEFAULTS, Area, Mode, entries_of, modes_of
from tests.factories_writing import Work
from tests.support.releases import V1_5_0

FILES = ("create_document", "create_spreadsheet")


async def updated(
    work: Work, entries: dict[str, str], *, assistant: bool = False, keeps_wiki: bool = False
) -> dict[str, str]:
    session, agent = work.bench.session, work.bench.agent
    agent_id, org_id, space_id = agent.id, agent.org_id, work.private.id
    connection = await session.connection()

    def run(sync: Connection) -> None:
        config = alembic_config()
        config.attributes["connection"] = sync
        command.downgrade(config, V1_5_0)
        if assistant:
            sync.execute(
                text(
                    "UPDATE agent SET level = 4, connection_id = NULL, model = NULL,"
                    " assistant = true WHERE id = :i"
                ),
                {"i": agent_id},
            )
        if keeps_wiki:
            sync.execute(
                text("INSERT INTO wiki_care (org_id, space_id, agent_id) VALUES (:o, :s, :i)"),
                {"o": org_id, "s": space_id, "i": agent_id},
            )
        sync.execute(text("DELETE FROM agent_tool WHERE agent_id = :i"), {"i": agent_id})
        for tool, policy in entries.items():
            sync.execute(
                text(
                    "INSERT INTO agent_tool (org_id, agent_id, tool, policy)"
                    " VALUES (:o, :i, :t, :p)"
                ),
                {"o": org_id, "i": agent_id, "t": tool, "p": policy},
            )
        command.upgrade(config, "head")

    await connection.run_sync(run)
    session.expire_all()
    return await AgentRepository(session, uuid.UUID(str(org_id))).tool_entries(agent_id)


@pytest.mark.parametrize("wiki", list(Mode))
async def test_the_chats_area_says_the_same_after_the_update(work: Work, wiki: Mode) -> None:
    chosen = DEFAULTS | {Area.WIKI: wiki}
    before = {t: g.value for t, g in entries_of(chosen).items() if t not in FILES}
    stored = await updated(work, before, assistant=True)
    assert modes_of(stored) == chosen


@pytest.mark.parametrize(
    ("entries", "expected"),
    [
        ({"update_page": "block"}, "block"),
        ({"create_page": "confirm"}, "confirm"),
        ({"propose_new_page": "block", "update_page": "confirm"}, "block"),
        ({"update_page": "allow"}, None),
        ({"create_ticket": "block"}, None),
        ({}, None),
    ],
)
async def test_files_are_as_free_as_the_strictest_way_to_a_page(
    work: Work, entries: dict[str, str], expected: str | None
) -> None:
    stored = await updated(work, entries)
    assert [stored.get(tool) for tool in FILES] == [expected, expected]
    assert {t: stored.get(t) for t in entries} == entries


async def test_an_agent_that_keeps_a_wiki_makes_no_files(work: Work) -> None:
    stored = await updated(work, {"update_page": "allow"}, keeps_wiki=True)
    assert [stored.get(tool) for tool in FILES] == ["block", "block"]
