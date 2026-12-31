"""The chat's areas and modes (`assistant/areas.py`, pure) and their administration."""

from itertools import chain
from typing import Any

import pytest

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
from tests.factories_agents import Bench
from tests.factories_assistant import SETTINGS, set_up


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


async def test_it_is_off_until_an_administrator_switches_it_on(bench: Bench) -> None:
    people = bench.people
    assert (await people.alice.get("/api/assistant")).json()["available"] is False
    r = await people.alice.post("/api/assistant/chats")
    assert (r.status_code, r.json()["error"]["code"]) == (409, "assistant.off")
    before = (await people.admin.get(SETTINGS)).json()
    assert before["enabled"] is False and before["version"] == 0

    set_ = await set_up(bench)
    assert set_["enabled"] and set_["version"] == 1
    assert {a["area"]: a["mode"] for a in set_["areas"]} == {
        area.value: mode.value for area, mode in DEFAULTS.items()
    }
    assert (await people.alice.get("/api/assistant")).json()["available"] is True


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
