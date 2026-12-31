"""The chat's areas and modes (`assistant/areas.py`, pure) and their administration."""

from itertools import chain
from typing import Any

import pytest
from sqlalchemy import select

from app.core.principal import SystemRole
from app.modules.agents.models import Agent
from app.modules.agents.toolbox.base import Grant
from app.modules.agents.toolbox.catalog import CATALOG
from app.modules.agents.toolbox.policy import NOT_ASSISTANT
from app.modules.assistant.areas import (
    ALWAYS,
    AREAS,
    DEFAULTS,
    Area,
    Mode,
    entries_of,
    modes_of,
    tools_of,
    with_modes,
)
from app.modules.audit.models import AuditLog
from tests.factories import MakeUser
from tests.factories_agents import Bench
from tests.factories_assistant import SETTINGS, set_up

MODES = {area.value: mode.value for area, mode in DEFAULTS.items()}


def test_every_tool_of_the_catalog_stands_in_exactly_one_place() -> None:
    placed = [*chain.from_iterable(tools_of(area) for area in Area), *ALWAYS]
    assert len(placed) == len(set(placed))
    assert set(placed) | NOT_ASSISTANT == set(CATALOG) and not set(placed) & NOT_ASSISTANT


def test_every_mode_reads_back_as_itself() -> None:
    for area, tools in AREAS.items():
        for mode in tools.modes:
            assert modes_of(entries_of({area: mode}))[area] == mode, (area, mode)
        assert DEFAULTS[area] in tools.modes


def test_a_single_tool_set_by_hand_reads_as_no_mode_and_stays_until_the_area_is_set() -> None:
    entries: dict[str, str] = {k: v.value for k, v in entries_of(DEFAULTS).items()}
    entries |= {"update_page": Grant.BLOCK.value, "mcp__crm__find": Grant.ALLOW.value}
    assert modes_of(entries)[Area.WIKI] is None
    kept = with_modes(entries, {Area.MAIL: Mode.OFF})
    assert kept["update_page"] == "block" and kept["send_mail"] == "block"
    anew = with_modes(kept, {Area.WIKI: Mode.WRITE})
    assert "update_page" not in anew and anew["mcp__crm__find"] == "allow"


async def test_it_is_on_from_the_start_and_the_first_chat_makes_it(
    bench: Bench, make_user: MakeUser
) -> None:
    """Jan, 30 Dec 2026: on by default for everyone with AI, nothing to set up first."""
    people = bench.people
    owner = await make_user(SystemRole.OWNER)
    now = (await people.alice.get("/api/assistant")).json()
    assert now["available"] is True and now["agent_id"] is None
    assert now["has_model"] is True
    before = (await people.admin.get(SETTINGS)).json()
    assert before["enabled"] is True and before["version"] == 0
    assert {a["area"]: a["mode"] for a in before["areas"]} == MODES

    assert (await people.alice.post("/api/assistant/chats")).status_code == 201
    made = (await people.admin.get(SETTINGS)).json()
    assert (made["enabled"], made["version"], made["name"]) == (True, 1, "KI-Chat")
    assert {a["area"]: a["mode"] for a in made["areas"]} == MODES
    agent = await bench.session.scalar(select(Agent).where(Agent.assistant))
    assert agent is not None and agent.responsible_user_id == owner.id
    logged = await bench.session.scalar(select(AuditLog).where(AuditLog.target_id == agent.id))
    assert logged is not None and (logged.action, logged.actor_type) == ("assistant.set", "system")

    assert (await people.alice.post("/api/assistant/chats")).status_code == 201
    assert (await people.admin.get(SETTINGS)).json()["version"] == 1


async def test_switched_off_before_anybody_chatted_it_stays_off(bench: Bench) -> None:
    people = bench.people
    set_ = await set_up(bench, enabled=False)
    assert set_["enabled"] is False and set_["version"] == 1
    now = (await people.alice.get("/api/assistant")).json()
    assert now["available"] is False and now["agent_id"] is not None
    r = await people.alice.post("/api/assistant/chats")
    assert (r.status_code, r.json()["error"]["code"]) == (409, "assistant.off")
    assert (await set_up(bench))["enabled"] is True
    assert (await people.alice.post("/api/assistant/chats")).status_code == 201


async def test_a_first_saving_after_somebody_s_first_chat_is_a_conflict(bench: Bench) -> None:
    """The form was opened before the first chat made the row: it reloads, nothing is lost."""
    people = bench.people
    await people.alice.post("/api/assistant/chats")
    body = {"enabled": False, "name": "X", "instructions": "", "version": 0}
    r = await people.admin.put(SETTINGS, json=body)
    assert (r.status_code, r.json()["error"]["code"]) == (409, "assistant.version_conflict")
    assert r.json()["error"]["details"]["current_version"] == 1


async def test_without_ai_it_is_not_there(bench: Bench) -> None:
    await set_up(bench)
    guest = bench.people.clients["gast"]
    r = await guest.get("/api/assistant/chats")
    assert (r.status_code, r.json()["error"]["code"]) == (404, "assistant.not_found")
    assert (await guest.get("/api/assistant")).json() == {
        "available": False,
        "can_set_up": False,
        "has_model": False,
        "has_chats": False,
        "agent_id": None,
        "name": None,
        "areas": [],
        "without_tools": False,
    }


async def test_one_area_changes_alone_and_at_its_version(bench: Bench) -> None:
    admin = bench.people.admin
    first = await set_up(bench)
    changed = await set_up(bench, areas={"mail": "off"})
    modes = {a["area"]: a["mode"] for a in changed["areas"]}
    assert modes["mail"] == "off" and modes["wiki"] == "ask"
    stale: dict[str, Any] = {
        "enabled": False,
        "name": "X",
        "instructions": "",
        "version": first["version"],
    }
    r = await admin.put(SETTINGS, json=stale)
    assert (r.status_code, r.json()["error"]["code"]) == (409, "assistant.version_conflict")


@pytest.mark.parametrize(("area", "mode"), [("drive", "write"), ("agents", "ask")])
async def test_a_mode_the_area_does_not_have_is_refused(bench: Bench, area: str, mode: str) -> None:
    now = await set_up(bench)
    body = {"enabled": True, "name": "X", "instructions": "", "version": now["version"]}
    r = await bench.people.admin.put(SETTINGS, json=body | {"areas": {area: mode}})
    assert (r.status_code, r.json()["error"]["code"]) == (422, "assistant.mode_invalid")


async def test_only_who_manages_agents_sets_it_up(bench: Bench) -> None:
    for who in ("alice", "gast"):
        r = await bench.people.clients[who].get(SETTINGS)
        assert (r.status_code, r.json()["error"]["code"]) == (404, "assistant.not_found")


async def test_it_is_no_colleague(bench: Bench) -> None:
    """In no list of agents, not addressable, not to be assigned a ticket or deleted."""
    await set_up(bench, name="Hausassistenz")
    admin, alice = bench.people.admin, bench.people.alice
    for path in ("/api/agents", "/api/directory?q=Haus"):
        for client in (admin, alice):
            r = await client.get(path)
            assert r.status_code == 200, r.text
            assert "Hausassistenz" not in r.text, path
    agent_id = (await admin.get(SETTINGS)).json()["agent_id"]
    r = await alice.post("/api/dms", json={"agent_id": agent_id})
    assert r.status_code == 404, r.text
    r = await admin.delete(f"/api/agents/{agent_id}?version=1")
    assert (r.status_code, r.json()["error"]["code"]) == (409, "agent.built_in"), r.text
