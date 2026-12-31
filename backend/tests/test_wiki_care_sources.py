"""What reaches the agent that keeps a wiki: an import, many files at once, the files put
down loosely (as the AI chat does); and what ends with an agent that is replaced."""

from datetime import timedelta
from typing import Any

import pytest
from sqlalchemy import func, select

from app.core.clock import utcnow
from app.core.outbox import Event
from app.core.permissions import SpaceRole
from app.core.principal import Principal
from app.modules.automations.event_models import AutomationEvent
from app.modules.automations.firing import fire_next
from app.modules.automations.models import Automation
from app.modules.spaces.repository import SpaceRepository
from app.modules.wiki.events import SPACE_IMPORTED
from app.modules.wiki_care.handlers import wiki_care_import
from tests.factories_agents import Bench
from tests.factories_automations import finish_runs, reload, runs_of
from tests.factories_writing import events
from tests.test_automation_events import take_in
from tests.test_vault_zip import pack
from tests.test_wiki_attachments import _uploaded
from tests.test_wiki_care import own_space, pages_of, set_up
from tests.test_wiki_care_at_work import rule_of

QUARTER = timedelta(minutes=15)


@pytest.fixture
async def space(bench: Bench) -> dict[str, Any]:
    found = await own_space(bench.people.alice)
    await set_up(bench.people.alice, found["id"])
    return found


# --- an import -------------------------------------------------------------------------

NOTES = {f"Artikel {i}.md": f"# Artikel {i}\n\nBienen {i}." for i in range(3)}
OKF = {n: f"---\ntype: Note\n---\n{t}" for n, t in NOTES.items()} | {
    "index.md": '---\nokf_version: "0.3"\n---\n'
}
VAULT = NOTES | {".obsidian/app.json": "{}"}


async def imported(bench: Bench, space_id: object, files: dict[str, Any]) -> Event:
    r = await bench.people.alice.post(
        f"/api/spaces/{space_id}/import",
        content=pack(files),
        headers={"content-type": "application/zip"},
    )
    assert r.is_success, r.text
    return Event.of((await events(bench.session, SPACE_IMPORTED))[-1])


@pytest.mark.parametrize("files", [NOTES, OKF, VAULT], ids=["markdown", "okf", "obsidian"])
async def test_an_import_brings_the_check_forward(bench: Bench, space: Any, files: Any) -> None:
    weekly = await rule_of(bench, None)
    event = await imported(bench, space["id"], files)
    assert event.payload == {"space_id": space["id"]}  # ids only
    for _ in range(2):  # handed over again: the same
        await wiki_care_import(bench.session, event)
        found = await reload(bench.session, weekly.id)
        assert found.next_due_at == event.created_at + QUARTER
    fired = await fire_next(bench.session, event.created_at + QUARTER)
    assert fired not in (None, True)
    after = await reload(bench.session, weekly.id)
    assert after.next_due_at is not None  # once: then on its ordinary day again
    assert (after.next_due_at.isoweekday(), after.next_due_at > event.created_at + QUARTER) == (
        1,
        True,
    )
    assert len(await runs_of(bench.session, weekly.id)) == 1


async def test_an_import_of_nothing_new_wakes_nobody(bench: Bench, space: Any) -> None:
    await imported(bench, space["id"], NOTES)
    await imported(bench, space["id"], NOTES)  # all there already
    assert len(await events(bench.session, SPACE_IMPORTED)) == 1


async def test_a_paused_or_deleted_check_stays_so(bench: Bench, space: Any) -> None:
    alice, weekly = bench.people.alice, await rule_of(bench, None)
    path = f"/api/automations/{weekly.id}"
    assert (await alice.post(f"{path}/pause", json={"version": weekly.version})).is_success
    due = (await reload(bench.session, weekly.id)).next_due_at
    event = await imported(bench, space["id"], NOTES)
    await wiki_care_import(bench.session, event)
    paused = await reload(bench.session, weekly.id)
    assert (paused.state, paused.next_due_at) == ("paused", due)
    assert (await alice.delete(path, params={"version": paused.version})).is_success
    await wiki_care_import(bench.session, event)
    assert (await reload(bench.session, weekly.id)).state == "deleted"


async def test_a_space_nobody_keeps_hears_nothing(bench: Bench) -> None:
    alice = bench.people.alice
    found = await own_space(alice)
    await wiki_care_import(bench.session, await imported(bench, found["id"], NOTES))
    assert await bench.session.scalar(select(func.count()).select_from(Automation)) == 0


# --- many files at once ----------------------------------------------------------------


async def take_all(bench: Bench, type_: str, at: Any) -> None:
    for i in range(len(await events(bench.session, type_))):
        await take_in(bench, type_, at + timedelta(milliseconds=i), i)


async def test_many_files_come_in_turns_of_four(bench: Bench, space: Any) -> None:
    alice, sources = bench.people.alice, (await pages_of(bench, space["id"]))["Quellen"]
    files = [
        (await _uploaded(alice, {"id": str(sources.id)}, f"q{i}.txt", b"Bienen."))["id"]
        for i in range(10)
    ]
    await take_all(bench, "attachment.uploaded", utcnow())
    rule, told = await rule_of(bench, "attachment.uploaded"), []
    while (at := (await reload(bench.session, rule.id)).next_due_at) is not None:
        fired = await fire_next(bench.session, at)
        assert fired not in (None, True)
        turn = await bench.session.scalars(
            select(AutomationEvent).where(AutomationEvent.firing_id == fired.firing_id)
        )
        told.append(sorted(files.index(e.ids["attachment_id"]) for e in turn))
        await finish_runs(bench.session)
    assert told == [[0, 1, 2, 3], [4, 5, 6, 7], [8, 9]]  # each once, the oldest first


# --- loose files -----------------------------------------------------------------------


async def test_loose_files_are_no_sources(bench: Bench, space: Any) -> None:
    """A file attached to the AI chat, or dropped among a space's files, lies on the page
    for loose files: neither it nor that page wakes the carer."""
    alice, sid = bench.people.alice, space["id"]
    page = (await alice.post(f"/api/spaces/{sid}/files/page")).json()
    await _uploaded(alice, {"id": page["page_id"]}, "angebot.txt", b"Bienen.")
    await take_in(bench, "page.changed", utcnow())  # the page made for them
    await take_in(bench, "attachment.uploaded", utcnow())
    rules = [await rule_of(bench, e) for e in ("attachment.uploaded", "page.changed")]
    assert [rule.next_due_at for rule in rules] == [None, None]
    assert await bench.session.scalar(select(func.count()).select_from(AutomationEvent)) == 0


async def test_an_ordinary_rule_hears_loose_files(bench: Bench, space: Any) -> None:
    alice, sid = bench.people.alice, space["id"]
    body = {
        "agent_id": str(bench.agent.id),
        "place": {"type": "dm"},
        "instruction": "Lies mit.",
        "schedule": {
            "kind": "event",
            "event_type": "attachment.uploaded",
            "quiet_seconds": 60,
            "watch_space_id": sid,
        },
    }
    await SpaceRepository(bench.session).set_member(
        sid, Principal.agent(bench.agent.id), SpaceRole.VIEWER
    )
    made = await alice.post("/api/automations", json=body)
    assert made.is_success, made.text
    page = (await alice.post(f"/api/spaces/{sid}/files/page")).json()
    await _uploaded(alice, {"id": page["page_id"]}, "angebot.txt", b"Bienen.")
    await take_in(bench, "attachment.uploaded", utcnow())
    assert (await reload(bench.session, made.json()["id"])).next_due_at is not None


# --- an agent that is replaced ---------------------------------------------------------


async def test_an_edited_weekly_check_ends_with_its_agent(bench: Bench, space: Any) -> None:
    """Whatever became of the three tasks; another task given to that agent stays."""
    alice, weekly = bench.people.alice, await rule_of(bench, None)
    body = {"instruction": "Prüfe das Wiki, aber kurz.", "version": weekly.version}
    assert (await alice.patch(f"/api/automations/{weekly.id}", json=body)).is_success
    agent_id = str(weekly.agent_id)
    own = await alice.post(
        "/api/automations",
        json={
            "agent_id": agent_id,
            "place": {"type": "dm"},
            "instruction": "Erinnere mich freitags.",
            "schedule": {"kind": "recurring", "cron": "0 9 * * 5", "time_zone": "UTC"},
        },
    )
    assert own.is_success, own.text
    path = f"/api/agents/{agent_id}"
    version = (await alice.get(path)).json()["version"]
    assert (await alice.patch(path, json={"status": "paused", "version": version})).is_success
    await set_up(alice, space["id"])
    tasks = (await alice.get("/api/automations", params={"limit": 50})).json()["items"]
    assert [t["id"] for t in tasks if t["agent"]["id"] == agent_id] == [own.json()["id"]]
    assert len(tasks) == 4
