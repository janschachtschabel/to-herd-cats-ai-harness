"""Plan M10 decision 20, task 19 (writing part): `create_event` and `update_event` write
only where the space takes direct writes from agents, with full sight of the event,
people and agents of the system as attendees only, never carrying what the run read to
someone who may not read it; under the personal mark and in her own calendar only
after the asking person's release; a step taken up again writes nothing twice."""

import uuid
from dataclasses import replace

import pytest
from sqlalchemy import select

from app.core.permissions import SpaceRole
from app.modules.agents.personal_mark import ReleaseFirst
from app.modules.agents.run_models import StopReason
from app.modules.agents.toolbox import calendar_write_args as args
from app.modules.agents.toolbox.base import NOT_FOUND, Subject
from app.modules.agents.toolbox.calendar_write_checks import (
    ADDRESSES_REFUSED,
    OWN_ONLY_ALONE,
    PRIVATE,
    PROPOSE_INSTEAD,
)
from app.modules.agents.toolbox.calendar_writing import UID_DOMAIN, event_subjects
from app.modules.agents.toolbox.catalog import CATALOG
from app.modules.agents.toolbox.policy import Grant, watched
from app.modules.agents.toolbox.writing import LEAKS
from app.modules.calendars.event_models import CalendarEvent
from app.modules.spaces.models import AgentWritePolicy
from tests.factories_agent_calendar import (
    Team,
    ctx_in,
    event_in,
    invite_to,
    personal_channel,
    read_event,
    team,
)
from tests.factories_agents import Bench
from tests.factories_calendar_writing import (
    WHEN,
    address,
    by_run,
    create,
    made_id,
    person,
    update,
)
from tests.factories_freebusy import personal_calendar
from tests.factories_personal import pending
from tests.factories_spaces import MakeSpace
from tests.factories_tools import call
from tests.factories_writing import set_level
from tests.test_personal_agent_reach import pia
from tests.test_run_replay import Crash, die_after, take_up_again
from tests.test_run_scope_places import channel_in


async def direct(bench: Bench, make_space: MakeSpace, **kw: object) -> Team:
    """A team space that takes direct writes, the agent an editor there."""
    s = await team(bench, make_space, **kw)  # type: ignore[arg-type]
    await bench.join(s.space, SpaceRole.EDITOR)
    s.space.agent_write_policy = AgentWritePolicy.DIRECT
    await bench.session.flush()
    return s


async def _row(bench: Bench, event_id: object) -> CalendarEvent:
    found = await bench.session.get(CalendarEvent, uuid.UUID(str(event_id)), populate_existing=True)
    assert found is not None
    return found


async def test_create_event_writes_only_where_the_space_takes_direct_writes(
    bench: Bench, make_space: MakeSpace
) -> None:
    s = await team(bench, make_space, name="S")
    await bench.join(s.space, SpaceRole.EDITOR)
    ctx = await ctx_in(bench, (await channel_in(bench, s.space)).id)
    refused = await create(ctx, s.calendar["id"])
    assert refused.failed and refused.text == PROPOSE_INSTEAD
    assert await by_run(bench.session, ctx.run.id) == []
    s.space.agent_write_policy = AgentWritePolicy.DIRECT
    await bench.session.flush()
    event_id = made_id(await create(ctx, s.calendar["id"]))
    [made] = await by_run(bench.session, ctx.run.id)
    assert made.id == event_id and made.calendar_id == uuid.UUID(s.calendar["id"])
    assert (made.organizer_type, made.organizer_id) == ("user", bench.people.users["alice"].id)
    assert made.uid.endswith(f"@{UID_DOMAIN}") and made.copy_out is True
    viewer = await team(bench, make_space, name="Lesen")  # the agent only reads there
    viewer.space.agent_write_policy = AgentWritePolicy.DIRECT
    await bench.session.flush()
    alone = await ctx_in(bench)
    assert (await create(alone, viewer.calendar["id"])).text == "Not allowed here."
    assert (await create(alone, uuid.uuid4())).text == NOT_FOUND


async def test_a_marked_run_waits_for_release_before_it_creates_or_changes_any_event(
    bench: Bench, make_space: MakeSpace
) -> None:
    """An event with an invitee in a space's calendar: under the mark, neither made nor
    changed until the asking person released exactly that call."""
    s = await direct(bench, make_space, members=("alice", "bob"), name="S")
    ctx = await ctx_in(bench)
    ctx.reads.personal = True
    bob = person(bench.people.users["bob"].id)
    with pytest.raises(ReleaseFirst):
        await create(ctx, s.calendar["id"], attendees=[bob])
    assert await by_run(bench.session, ctx.run.id) == []
    released = replace(ctx, released=True)
    event_id = made_id(await create(released, s.calendar["id"], attendees=[bob]))
    with pytest.raises(ReleaseFirst):
        await update(replace(ctx, owed=type(ctx.owed)()), event_id, 2, title="Neu")
    assert (await _row(bench, event_id)).title == "Planung"
    assert not (await update(released, event_id, 2, title="Neu")).failed
    assert (await _row(bench, event_id)).title == "Neu"


async def test_writing_into_an_own_calendar_waits_for_the_persons_release_and_only_alone(
    bench: Bench, make_space: MakeSpace
) -> None:
    alice = bench.people.users["alice"]
    mine = await personal_calendar(bench.people.alice, bench.session, alice)
    await set_level(bench, 3)
    body = {"calendar_id": mine, "title": "Zahnarzt", **WHEN}
    bench.stub.state.replies.extend([call("create_event", **body), {"content": "Eingetragen."}])
    await bench.say("Trag den Zahnarzt ein")
    assert await bench.run_next() is None  # waits for her release
    [approval] = await pending(bench.people.alice)
    assert approval["tool"] == "create_event" and approval["args"]["title"] == "Zahnarzt"
    assert await pending(bench.people.bob) == []
    made = select(CalendarEvent.id).where(CalendarEvent.title == "Zahnarzt")
    assert list(await bench.session.scalars(made)) == []
    decided = await bench.people.alice.post(
        f"/api/approvals/{approval['id']}/decide",
        json={"decision": "approve", "version": approval["version"]},
    )
    assert decided.status_code == 200, decided.text
    assert await bench.run_next() == StopReason.COMPLETED
    run_id = uuid.UUID(approval["run_id"])
    [made] = await by_run(bench.session, run_id)
    assert (made.title, made.calendar_id) == ("Zahnarzt", uuid.UUID(mine))
    assert made.organizer_id == alice.id
    # Not alone with her: her personal agent finds her calendar, and may not write it.
    agent = await pia(bench)
    agent.level = 3
    elsewhere = await ctx_in(bench, await personal_channel(bench), agent=agent)
    assert (await create(elsewhere, mine)).text == OWN_ONLY_ALONE
    # Another agent elsewhere does not even find it.
    s = await direct(bench, make_space, name="S")
    there = await ctx_in(bench, (await channel_in(bench, s.space)).id)
    assert (await create(there, mine)).text == NOT_FOUND


async def test_update_event_cannot_touch_a_private_event_the_run_sees_only_as_busy(
    bench: Bench, make_space: MakeSpace
) -> None:
    s = await direct(bench, make_space, members=("alice", "bob"), name="S")
    hidden = await event_in(bench, s.calendar, who="bob", title="Geheim", visibility="private")
    ctx = await ctx_in(bench, (await channel_in(bench, s.space)).id)
    result = await update(ctx, hidden, 1, title="Offen")
    assert result.failed and result.text == PRIVATE
    assert "Geheim" not in result.text
    body = args.UpdateEventArgs.model_validate({"event_id": hidden, "version": 1, "title": "x"})
    assert await event_subjects(ctx, body) is None
    assert (await _row(bench, hidden)).title == "Geheim"


async def test_a_run_that_read_another_team_cannot_write_an_event_its_invitees_would_read(
    bench: Bench, make_space: MakeSpace
) -> None:
    """Alone with Alice the run reads Other (Bob is no member) and S: nothing of it goes
    into S, nor into Other with Bob invited, nor into Other's event Bob attends."""
    s = await direct(bench, make_space, members=("alice", "bob"), name="S")
    other = await direct(bench, make_space, members=("alice",), name="Other")
    secret = await event_in(bench, other.calendar, title="Fusion")
    shared = await event_in(bench, other.calendar, title="Mit Bob")
    await invite_to(bench, shared, "alice", "bob")
    ctx = await ctx_in(bench)
    assert "Fusion" in (await read_event(ctx, secret)).text
    assert other.space.id in ctx.reads.spaces
    bob = person(bench.people.users["bob"].id)
    assert (await create(ctx, s.calendar["id"])).text == LEAKS
    assert (await create(ctx, other.calendar["id"], attendees=[bob])).text == LEAKS
    version = (await _row(bench, shared)).version
    assert (await update(ctx, shared, version, title="Fusion am Montag")).text == LEAKS
    assert (await _row(bench, shared)).title == "Mit Bob"
    assert not (await create(ctx, other.calendar["id"])).failed  # Other's readers: fine


async def test_a_replayed_step_creates_no_second_event(
    bench: Bench, make_space: MakeSpace, monkeypatch: pytest.MonkeyPatch
) -> None:
    s = await direct(bench, make_space, name="S")
    await set_level(bench, 3)
    body = {"calendar_id": s.calendar["id"], "title": "Einmal", **WHEN}
    bench.stub.state.replies.extend([call("create_event", **body), {"content": "Done."}])
    posted = await bench.say("Trag es ein")
    run_id = uuid.UUID(posted["agent_run"]["id"])
    die_after(monkeypatch, "call_tool")
    with pytest.raises(Crash):
        await bench.run_next()
    monkeypatch.undo()
    assert len(await by_run(bench.session, run_id)) == 1
    assert await take_up_again(bench) == StopReason.COMPLETED
    [made] = await by_run(bench.session, run_id)  # replayed from the journal
    assert made.title == "Einmal"


async def test_update_event_names_its_subject_and_a_stale_version_is_a_tool_error(
    bench: Bench, make_space: MakeSpace
) -> None:
    s = await direct(bench, make_space, name="S")
    event_id = await event_in(bench, s.calendar, title="Vorher")
    ctx = await ctx_in(bench, (await channel_in(bench, s.space)).id)
    body = args.UpdateEventArgs.model_validate({"event_id": event_id, "version": 1, "title": "x"})
    assert await event_subjects(ctx, body) == [Subject("event", uuid.UUID(event_id), 1, s.space.id)]
    stale = await update(ctx, event_id, 7, title="Nachher")
    assert stale.failed and "event.version_conflict" in stale.text
    assert (await _row(bench, event_id)).title == "Vorher"
    done = await update(ctx, event_id, 1, title="Nachher")
    assert not done.failed and "version 2" in done.text
    row = await _row(bench, event_id)
    assert (row.title, row.version, row.copy_out) == ("Nachher", 2, True)
    assert (await update(ctx, event_id, 2)).text == "Refused (event.no_change)."


async def test_internal_attendees_are_allowed_external_addresses_refused_in_create_and_update(
    bench: Bench, make_space: MakeSpace
) -> None:
    s = await direct(bench, make_space, members=("alice", "bob"), name="S")
    ctx = await ctx_in(bench, (await channel_in(bench, s.space)).id)
    bob, agent = person(bench.people.users["bob"].id), {"type": "agent", "id": str(bench.agent.id)}
    guest = address("gast@example.org")
    assert (await create(ctx, s.calendar["id"], attendees=[bob, guest])).text == ADDRESSES_REFUSED
    assert await by_run(bench.session, ctx.run.id) == []
    event_id = made_id(await create(ctx, s.calendar["id"], attendees=[bob]))
    listed = f"/api/events/{event_id}/attendees"
    attendees = (await bench.people.alice.get(listed)).json()["items"]
    assert [a["principal_id"] for a in attendees] == [bob["id"]]
    row = await _row(bench, event_id)
    r = await bench.people.alice.put(  # Alice adds an address herself
        listed, json={"version": row.version, "attendees": [bob, guest]}
    )
    assert r.status_code == 200, r.text
    version = (await _row(bench, event_id)).version
    refused = await update(ctx, event_id, version, attendees=[bob, address("x@example.org")])
    assert refused.text == ADDRESSES_REFUSED
    assert not (await update(ctx, event_id, version, attendees=[agent])).failed
    kept = (await bench.people.alice.get(listed)).json()["items"]
    assert sorted((a["type"], a["principal_id"] or a["email"]) for a in kept) == [
        ("agent", agent["id"]),
        ("email", "gast@example.org"),
    ]


def test_event_rule_runs_ask_before_writing_events() -> None:
    """In an event rule's run a direct calendar write that is `allow` asks its owner;
    a proposal stays as granted (M7 review, finding 8)."""
    for name in ("create_event", "update_event", "invite_external"):
        assert watched(Grant.ALLOW, CATALOG[name], event_rule=True) == Grant.CONFIRM
        assert watched(Grant.ALLOW, CATALOG[name], event_rule=False) == Grant.ALLOW
    assert watched(Grant.ALLOW, CATALOG["propose_event"], event_rule=True) == Grant.ALLOW
