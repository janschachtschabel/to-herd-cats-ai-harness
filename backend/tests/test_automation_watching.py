"""What else a rule listens to (setting up agents, Jan, 25 Dec 2026): pages that change,
events of a calendar, mail a team mailbox took in. Pages and events are collected: the
rule waits its quiet time and starts one run for all of them. A rule in the owner's DM
with the agent listens to a space she names, by her own and the agent's rights now."""

import uuid
from dataclasses import replace
from datetime import timedelta
from typing import Any

import pytest
from sqlalchemy import select

from app.core.authorship import Authorship
from app.core.outbox import Event
from app.core.permissions import SpaceRole
from app.core.principal import Principal
from app.modules.agents import memory
from app.modules.agents.run_models import StopReason
from app.modules.ai.models import AiPolicy
from app.modules.automations import event_rules
from app.modules.automations import runs as automation_runs
from app.modules.automations.event_models import AutomationEvent
from app.modules.automations.event_rules import on_event
from app.modules.automations.firing import fire_next
from app.modules.automations.models import Automation, FiringOutcome, PausedReason
from app.modules.spaces.repository import SpaceRepository
from app.modules.wiki.models import Page
from tests.factories_automations import T0, finish_runs, notified, reload, ruled, runs_of
from tests.factories_calendar import new_calendar, new_event
from tests.factories_wiki import new_page, publish
from tests.factories_writing import Work, events
from tests.test_access import actor_of
from tests.test_automation_events import _channel, _first_turn, take_in

QUIET = 300
END = T0 + timedelta(seconds=QUIET)
CHANGED = "page.changed"


async def write(work: Work, page_id: str, text: str) -> None:
    page = (await work.admin.get(f"/api/pages/{page_id}")).json()
    r = await work.admin.patch(
        f"/api/pages/{page_id}", json={"content_md": text, "version": page["version"]}
    )
    assert r.status_code == 200, r.text


async def watching(work: Work, event_type: str = CHANGED, space: Any = None) -> Automation:
    """Alice's rule in her DM with the agent, listening to `space`."""
    alice = work.bench.people.users["alice"]
    row = Automation(
        org_id=alice.org_id,
        owner_user_id=alice.id,
        agent_id=work.bench.agent.id,
        conversation_id=uuid.UUID(work.bench.dm_id),
        instruction="Fasse zusammen, was sich geändert hat.",
        kind="event",
        event_type=event_type,
        quiet_seconds=QUIET,
        watch_space_id=(space or work.space).id,
        state="active",
    )
    work.bench.session.add(row)
    await work.bench.session.flush()
    return row


async def due(work: Work, rule: Automation) -> Any:
    return (await reload(work.bench.session, rule.id)).next_due_at


async def test_changes_of_pages_are_collected_into_one_run(work: Work) -> None:
    bench, channel = work.bench, await _channel(work)
    rule = await ruled(bench, channel, CHANGED)
    page_id = await work.page("GEHEIM-TITEL")
    await take_in(bench, CHANGED, T0)
    assert await runs_of(bench.session, rule.id) == []  # never at once
    assert await due(work, rule) == END
    await write(work, page_id, "GEHEIM-TEXT")
    await take_in(bench, CHANGED, T0 + timedelta(seconds=60))
    assert await due(work, rule) == END  # a page edited on and on does not put it off
    assert await fire_next(bench.session, END) is not None
    [run] = await runs_of(bench.session, rule.id)
    bench.stub.state.replies.append({"content": "Gelesen."})
    assert await bench.run_next() == StopReason.COMPLETED
    turn = _first_turn(bench)
    assert f"page_id: {page_id}" in turn and "events: 2" in turn
    assert "GEHEIM" not in turn
    await finish_runs(bench.session)
    await write(work, page_id, "drei")  # within the quiet time after the run
    await take_in(bench, CHANGED, END + timedelta(seconds=10))
    assert await due(work, rule) == END + timedelta(seconds=QUIET + 10)
    assert run.user_id == rule.owner_user_id


async def test_only_a_published_page_whose_content_changed_is_told(work: Work) -> None:

    session = work.bench.session
    draft = await new_page(work.admin, work.space.id, "Entwurf", content_md="eins")
    await write(work, draft["id"], "zwei")
    assert await events(session, CHANGED) == []
    page = (await work.admin.get(f"/api/pages/{draft['id']}")).json()
    await publish(work.admin, page)
    [told] = await events(session, CHANGED)
    assert (told.payload, told.subject_id) == ({"page_id": page["id"]}, uuid.UUID(page["id"]))
    await write(work, page["id"], "zwei")  # nothing new
    assert len(await events(session, CHANGED)) == 1
    await write(work, page["id"], "drei")
    assert len(await events(session, CHANGED)) == 2


async def test_an_agents_memory_is_no_knowledge_that_changed(work: Work) -> None:
    bench = work.bench
    rule = await ruled(bench, await _channel(work), CHANGED)
    admin, agent = bench.people.users["admin"], bench.agent
    by = Authorship(Principal.agent(agent.id), None)
    actor = await actor_of(bench.session, admin)
    await memory.write(bench.session, actor, agent.id, work.space.id, "eins", by)
    await memory.write(bench.session, actor, agent.id, work.space.id, "zwei", by)
    await take_in(bench, CHANGED, T0)
    assert await due(work, rule) is None


async def test_a_locked_page_and_a_page_of_another_space_tell_nothing(work: Work) -> None:

    bench = work.bench
    rule = await watching(work)
    other = await new_page(work.admin, work.private.id, "Geheim", content_md="x")
    await publish(work.admin, other)
    await take_in(bench, CHANGED, T0)
    assert await due(work, rule) is None
    page_id = await work.page()
    page = await bench.session.get(Page, uuid.UUID(page_id))
    assert page is not None
    page.no_ai = True
    await bench.session.flush()
    await take_in(bench, CHANGED, T0)
    assert await due(work, rule) is None


async def test_a_rule_in_the_dm_runs_there_for_the_space_it_watches(work: Work) -> None:
    bench = work.bench
    rule = await watching(work)
    page_id = await work.page()
    await take_in(bench, CHANGED, T0)
    assert await fire_next(bench.session, END) is not None
    [run] = await runs_of(bench.session, rule.id)
    assert str(run.conversation_id) == bench.dm_id
    bench.stub.state.replies.append({"content": "Neu: Regeln."})
    assert await bench.run_next() == StopReason.COMPLETED
    assert f"page_id: {page_id}" in _first_turn(bench)
    assert (await bench.messages())[-1]["body_md"] == "Neu: Regeln."


@pytest.mark.parametrize("who", ["owner", "agent"])
async def test_whoever_lost_the_space_ends_the_rule_in_the_dm(work: Work, who: str) -> None:
    bench = work.bench
    rule = await watching(work)
    await work.page()
    await take_in(bench, CHANGED, T0)
    gone = (
        Principal.user(bench.people.users["alice"].id)
        if who == "owner"
        else Principal.agent(bench.agent.id)
    )
    await SpaceRepository(bench.session).remove_member(work.space.id, gone)
    await fire_next(bench.session, END)
    after = await reload(bench.session, rule.id)
    assert (after.state, after.paused_reason) == ("paused", PausedReason.OWNER)
    assert await runs_of(bench.session, rule.id) == []


async def test_the_owner_hears_that_the_agent_lost_the_space(work: Work) -> None:
    """Somebody else took the agent out of the space: the owner, the only one who can
    act on a rule in her own DM, is told, and why."""
    bench = work.bench
    rule = await watching(work)
    await work.page()
    await take_in(bench, CHANGED, T0)
    agent = f"/api/spaces/{work.space.id}/members/agent/{bench.agent.id}"
    r = await work.admin.delete(agent)
    assert r.status_code == 204, r.text
    await fire_next(bench.session, END)
    alice = bench.people.users["alice"]
    assert await notified(bench.session, rule.id) == [(alice.id, "automation")]
    [entry] = (await bench.people.alice.get("/api/activity")).json()["items"]
    assert entry["automation"] == {
        "id": str(rule.id),
        "paused_reason": "owner",
        "agent_lost_space": True,
    }
    shown = (await bench.people.alice.get(f"/api/automations/{rule.id}")).json()
    assert (shown["paused_reason"], shown["agent_lost_space"]) == ("owner", True)


async def test_a_space_closed_to_ai_tells_the_dm_nothing(work: Work) -> None:
    rule = await watching(work)
    await work.page()
    work.space.ai_policy = AiPolicy.NONE
    await work.bench.session.flush()
    await take_in(work.bench, CHANGED, T0)
    fired = await fire_next(work.bench.session, END)
    assert fired is not None and fired.outcome == FiringOutcome.SKIPPED_POLICY
    assert await runs_of(work.bench.session, rule.id) == []


async def test_events_of_a_calendar_are_collected(work: Work) -> None:
    bench = work.bench
    rule = await watching(work, "calendar.changed")
    calendar = await new_calendar(work.admin, work.space.id)
    made = await new_event(work.admin, calendar["id"], title="GEHEIM-TERMIN")
    await take_in(bench, "calendar_event.created", T0)
    assert await due(work, rule) == END
    assert await fire_next(bench.session, END) is not None
    bench.stub.state.replies.append({"content": "Gesehen."})
    assert await bench.run_next() == StopReason.COMPLETED
    turn = _first_turn(bench)
    assert 'type="calendar.changed"' in turn
    assert f"event_id: {made['id']}" in turn and f"calendar_id: {calendar['id']}" in turn
    assert "GEHEIM" not in turn


async def test_a_private_event_and_an_update_of_nothing_tell_nothing(work: Work) -> None:
    bench = work.bench
    rule = await watching(work, "calendar.changed")
    calendar = await new_calendar(work.admin, work.space.id)
    await new_event(work.admin, calendar["id"], visibility="private")
    await take_in(bench, "calendar_event.created", T0)
    assert await due(work, rule) is None
    made = await new_event(work.admin, calendar["id"])
    told = Event.of((await events(bench.session, "calendar_event.created"))[-1])
    empty = replace(told, type="calendar_event.updated", payload={**told.payload, "fields": []})
    await on_event(bench.session, empty, T0)
    assert await due(work, rule) is None
    r = await work.admin.patch(
        f"/api/events/{made['id']}", json={"title": "Neu", "version": made["version"]}
    )
    assert r.status_code == 200, r.text
    await take_in(bench, "calendar_event.updated", T0)
    assert await due(work, rule) == END


async def test_a_rules_own_change_never_starts_it_again(work: Work) -> None:
    """The page it was told of, changed by its own run: no loop."""
    bench, channel = work.bench, await _channel(work)
    rule = await ruled(bench, channel, CHANGED)
    page_id = await work.page()
    await take_in(bench, CHANGED, T0)
    await fire_next(bench.session, END)
    [run] = await runs_of(bench.session, rule.id)
    await finish_runs(bench.session)
    await write(work, page_id, "vom Agenten")
    (await events(bench.session, CHANGED))[-1].run_id = run.id
    await bench.session.flush()
    await take_in(bench, CHANGED, END + timedelta(seconds=1))
    assert await due(work, rule) is None


async def test_the_agent_joins_a_space_it_may_only_then_watch(work: Work) -> None:
    rule = await watching(work, space=work.private)

    page = await new_page(work.admin, work.private.id, "Neu", content_md="x")
    await publish(work.admin, page)
    await take_in(work.bench, CHANGED, T0)
    assert await due(work, rule) is None  # the agent reads nothing there
    await work.bench.join(work.private, SpaceRole.VIEWER)
    await write(work, page["id"], "y")
    await take_in(work.bench, CHANGED, T0)
    assert await due(work, rule) == END


async def test_more_than_a_run_is_told_waits_for_the_next(
    work: Work, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Nothing collected is taken without being told: the oldest first, the rest a quiet
    time later; a term that starts no run takes none."""
    monkeypatch.setattr(event_rules, "MAX_OBJECTS", 2)
    bench, rule = work.bench, await watching(work)
    pages = [await work.page(f"Seite {i}") for i in range(3)]
    for i in range(3):
        await take_in(bench, CHANGED, T0, i)
    await write(work, pages[0], "noch einmal")  # its second change goes with the first
    await take_in(bench, CHANGED, T0)

    async def waiting() -> list[str]:
        rows = await bench.session.scalars(
            select(AutomationEvent.subject_id)
            .where(AutomationEvent.automation_id == rule.id, AutomationEvent.firing_id.is_(None))
            .order_by(AutomationEvent.event_id)
        )
        return [str(subject) for subject in rows]

    fired = await fire_next(bench.session, END)
    assert fired is not None and fired.run_id is not None
    told = await automation_runs.assignment(bench.session, rule.org_id, fired.run_id)
    assert told is not None and told.event is not None
    assert (told.event.count, told.event.objects) == (3, [{"page_id": p} for p in pages[:2]])
    assert await waiting() == [pages[2]]
    second = END + timedelta(seconds=QUIET)
    assert await due(work, rule) == second
    busy = await fire_next(bench.session, second)  # the first run is still open
    assert busy is not None and busy.outcome == FiringOutcome.SKIPPED_BUSY
    assert await waiting() == [pages[2]]
    await finish_runs(bench.session)
    third = await due(work, rule)
    assert third == second + timedelta(seconds=QUIET)
    fired = await fire_next(bench.session, third)
    assert fired is not None and fired.run_id is not None
    assert (await waiting(), await due(work, rule)) == ([], None)
