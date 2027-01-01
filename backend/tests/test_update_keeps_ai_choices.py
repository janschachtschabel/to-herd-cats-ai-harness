"""What an administrator had forbidden in 1.4.0 stays forbidden after the update, and only
that (migration `d4b8f2a6c1e3`)."""

import uuid

import pytest
from alembic import command
from sqlalchemy import text
from sqlalchemy.engine import Connection

from app.core.migrations import alembic_config
from app.modules.agents.repository import AgentRepository
from app.modules.agents.toolbox.base import Grant
from app.modules.agents.toolbox.catalog import CATALOG
from app.modules.agents.toolbox.policy import effective
from app.modules.assistant.areas import AREAS, DEFAULTS, Area, Mode, entries_of, modes_of, tools_of
from tests.factories_writing import Work
from tests.support.releases import V1_4_0

FILES = {"create_document", "create_spreadsheet"}
NEW = {*tools_of(Area.BOARDS), *FILES, "create_page", "read_channel"}  # not in 1.4.0


def stored_by_1_4_0(**modes: Mode) -> dict[str, str]:
    """The defaults with these areas set, as 1.4.0 wrote them."""
    chosen = DEFAULTS | {Area(area): mode for area, mode in modes.items()}
    return {t: g.value for t, g in entries_of(chosen).items() if t not in NEW}


async def updated(
    work: Work, entries: dict[str, str], *, assistant: bool = False, twice: bool = False
) -> dict[str, str]:
    """The entries of the bench's agent after the update from 1.4.0 with `entries`; `twice`:
    back to 1.4.0 and updated again."""
    session = work.bench.session
    agent_id, org_id = work.bench.agent.id, work.bench.agent.org_id
    connection = await session.connection()

    def run(sync: Connection) -> None:
        config = alembic_config()
        config.attributes["connection"] = sync
        command.downgrade(config, V1_4_0)
        if assistant:
            sync.execute(
                text(
                    "UPDATE agent SET level = 4, connection_id = NULL, model = NULL,"
                    " assistant = true WHERE id = :i"
                ),
                {"i": agent_id},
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
        if twice:
            command.downgrade(config, V1_4_0)
            command.upgrade(config, "head")

    await connection.run_sync(run)
    session.expire_all()
    return await AgentRepository(session, uuid.UUID(str(org_id))).tool_entries(agent_id)


@pytest.mark.parametrize("twice", [False, True])
async def test_a_chat_with_every_area_off_stays_off(work: Work, twice: bool) -> None:
    off = stored_by_1_4_0(**{a.value: Mode.OFF for a in AREAS if a != Area.BOARDS})
    stored = await updated(work, off, assistant=True, twice=twice)
    assert set(modes_of(stored).values()) == {Mode.OFF}


@pytest.mark.parametrize("area", ["wiki", "tickets", "calendar", "mail", "drive", "agents"])
async def test_a_chat_with_one_area_off_gets_no_new_one(work: Work, area: str) -> None:
    stored = await updated(work, stored_by_1_4_0(**{area: Mode.OFF}), assistant=True)
    modes = modes_of(stored)
    assert (modes[Area(area)], modes[Area.BOARDS]) == (Mode.OFF, Mode.OFF)


@pytest.mark.parametrize("wiki", [Mode.ASK, Mode.READ, Mode.WRITE])
async def test_a_chat_that_forbids_no_reading_gets_whiteboards(work: Work, wiki: Mode) -> None:
    """`ask` for the wiki: saved as the defaults stand."""
    stored = await updated(work, stored_by_1_4_0(wiki=wiki), assistant=True)
    assert modes_of(stored) == DEFAULTS | {Area.WIKI: wiki}


@pytest.mark.parametrize(
    ("entries", "grant"),
    [
        ({"propose_new_page": "block"}, Grant.BLOCK),
        ({"propose_new_page": "confirm"}, Grant.CONFIRM),
        ({"propose_new_page": "block", "update_page": "confirm"}, Grant.BLOCK),
        ({"propose_new_page": "confirm", "update_page": "block"}, Grant.BLOCK),
        ({"propose_new_page": "allow", "update_page": "confirm"}, Grant.CONFIRM),
        ({"propose_new_page": "allow"}, Grant.ALLOW),
        ({"propose_page_change": "block"}, Grant.ALLOW),
        ({}, Grant.ALLOW),
    ],
)
async def test_making_pages_is_as_free_as_the_stricter_of_the_old_ways(
    work: Work, entries: dict[str, str], grant: Grant
) -> None:
    stored = await updated(work, entries)
    entry = stored.get("create_page")
    assert effective(3, CATALOG["create_page"], Grant(entry) if entry else None) == grant
    assert {t: stored.get(t) for t in entries} == entries
    assert not {"list_boards", "read_board"} & stored.keys()  # an agent's own level decides
