"""Plan M10 decision 20, task 19 (proposals): an agent's run proposes an event to the
person who asked it; she alone sees it (in the activity and the list), accepts it (the
event is made as hers, with her rights then and the AI mark) or rejects it, each at the
version read; open proposals expire after 14 days."""

import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

from httpx import AsyncClient
from sqlalchemy import select

from app.core.outbox import EventOutbox
from app.core.pagination import PageParams
from app.core.principal import Principal
from app.modules.agents.toolbox.catalog import offered
from app.modules.agents.toolbox.policy import Grant, allowed, effective
from app.modules.calendars.models import Calendar
from app.modules.calendars.proposal_models import EventProposalState
from app.modules.calendars.proposals import EXPIRES_AFTER, ProposalService
from app.modules.spaces.repository import SpaceRepository
from tests.factories_agent_calendar import ctx_in, team
from tests.factories_agents import Bench
from tests.factories_calendar_writing import made_id, person, proposals, propose
from tests.factories_spaces import MakeSpace
from tests.support.clock import SettableClock
from tests.test_run_scope_places import channel_in

URL = "/api/calendar/proposals"
WRITES = {"create_event": 3, "update_event": 3, "invite_external": 4}


async def _activity(client: AsyncClient) -> list[dict[str, Any]]:
    r = await client.get("/api/activity", params={"limit": 100})
    assert r.status_code == 200, r.text
    return [e for e in r.json()["items"] if e["reason"] == "event_proposal"]


def test_a_level_two_agent_can_only_propose() -> None:
    """Level 2 offers `propose_event` and no calendar write; level 3 the direct writes;
    `invite_external` only at level 4 and never looser than `confirm`."""
    specs = {s.name: s for s in offered(assistant=False)}
    at = {
        level: {s.name for s in allowed(level, offered(assistant=False), {})}
        for level in (1, 2, 3, 4)
    }
    assert "propose_event" not in at[1] and "propose_event" in at[2]
    assert not at[2] & set(WRITES)
    assert at[3] & set(WRITES) == {"create_event", "update_event"}
    assert set(WRITES) <= at[4]
    invite = specs["invite_external"]
    assert effective(4, invite, None) == Grant.CONFIRM
    assert effective(4, invite, Grant.ALLOW) == Grant.CONFIRM  # an entry only tightens
    assert effective(3, invite, Grant.ALLOW) == Grant.BLOCK


async def test_accepting_a_proposal_creates_the_event_as_the_person_with_the_ai_mark(
    bench: Bench, make_space: MakeSpace
) -> None:
    s = await team(bench, make_space, members=("alice", "bob"), name="S")
    ctx = await ctx_in(bench)
    bob = bench.people.users["bob"].id
    proposal_id = made_id(await propose(ctx, s.calendar["id"], attendees=[person(bob)]))
    alice = bench.people.alice
    listed = (await alice.get(URL)).json()["items"]
    assert [p["id"] for p in listed] == [str(proposal_id)]
    shown = listed[0]
    assert shown["title"] == "Planung" and shown["run_id"] == str(ctx.run.id)
    named = bench.people.users["bob"].name
    assert shown["attendees"] == [{"type": "user", "id": str(bob), "name": named}]
    [stored] = await proposals(bench.session)
    assert shown["created_at"] == stored.created_at.isoformat().replace("+00:00", "Z")
    told = await _activity(alice)
    assert [e["event_proposal"]["id"] for e in told] == [str(proposal_id)]
    assert told[0]["author"] == {"type": "agent", "id": str(bench.agent.id), "name": "Ava"}
    assert await _activity(bench.people.bob) == []  # hers alone
    r = await alice.post(f"{URL}/{proposal_id}/accept", json={"version": 1})
    assert r.status_code == 200, r.text
    event = r.json()
    assert event["by_agent"] is True  # the AI mark; the run stays in the column alone
    assert event["organizer"] == {"type": "user", "id": bench.people.id("alice")}
    assert event["calendar_id"] == s.calendar["id"] and event["title"] == "Planung"
    attendees = (await alice.get(f"/api/events/{event['id']}/attendees")).json()["items"]
    assert {a["principal_id"] for a in attendees} == {str(bob)}
    await bench.session.refresh(stored)
    assert stored.state == EventProposalState.ACCEPTED and stored.event_id == uuid.UUID(event["id"])
    assert (await alice.get(URL)).json()["items"] == []
    assert await _activity(alice) == []  # decided: it leaves the activity


async def test_accepting_checks_the_persons_rights_then(
    bench: Bench, make_space: MakeSpace
) -> None:
    """Proposed while Alice could write there; she has left the space since: refused,
    and the proposal stays open."""
    s = await team(bench, make_space, members=("alice", "bob"), name="S")
    proposal_id = made_id(await propose(await ctx_in(bench), s.calendar["id"]))
    alice = bench.people.users["alice"]
    await SpaceRepository(bench.session).remove_member(s.space.id, Principal.user(alice.id))
    r = await bench.people.alice.post(f"{URL}/{proposal_id}/accept", json={"version": 1})
    assert r.status_code == 404 and r.json()["error"]["code"] == "calendar.not_found"
    kept = await bench.people.alice.get(f"{URL}/{proposal_id}")
    assert kept.status_code == 200 and kept.json()["state"] == "open"
    assert kept.json()["version"] == 1


async def test_open_proposals_expire_after_fourteen_days(
    bench: Bench, make_space: MakeSpace
) -> None:
    s = await team(bench, make_space, name="S")
    ctx = await ctx_in(bench)
    at = datetime(2026, 12, 1, 9, tzinfo=UTC)
    clock = SettableClock(at)
    service = ProposalService(bench.session, clock)
    proposal_id = made_id(await propose(ctx, s.calendar["id"]))
    [stored] = await proposals(bench.session)
    assert stored.expires_at - stored.created_at == EXPIRES_AFTER == timedelta(days=14)
    stored.created_at, stored.expires_at = at, at + EXPIRES_AFTER
    await bench.session.flush()
    clock.set(at + EXPIRES_AFTER - timedelta(seconds=1))
    assert (await service.get(ctx.actor, proposal_id)).id == proposal_id
    clock.set(at + EXPIRES_AFTER)
    page = await service.page(ctx.actor, PageParams(limit=50))
    assert page.items == []
    # Through the API (the activity reads the database clock): past its end it is gone.
    stored.expires_at = datetime.now(UTC) - timedelta(days=1)
    await bench.session.flush()
    alice = bench.people.alice
    assert (await alice.get(URL)).json()["items"] == []
    assert (await alice.get(f"{URL}/{proposal_id}")).status_code == 404
    assert await _activity(alice) == []
    r = await alice.post(f"{URL}/{proposal_id}/accept", json={"version": 1})
    assert r.status_code == 409 and r.json()["error"]["code"] == "event_proposal.expired"


async def test_accepting_twice_or_with_a_stale_version_answers_409(
    bench: Bench, make_space: MakeSpace
) -> None:
    s = await team(bench, make_space, name="S")
    ctx = await ctx_in(bench)
    first = made_id(await propose(ctx, s.calendar["id"]))
    second = made_id(await propose(ctx, s.calendar["id"], title="Zweiter"))
    alice = bench.people.alice
    stale = await alice.post(f"{URL}/{first}/accept", json={"version": 2})
    assert stale.status_code == 409
    assert stale.json()["error"]["code"] == "event_proposal.version_conflict"
    assert (await alice.post(f"{URL}/{first}/accept", json={"version": 1})).status_code == 200
    again = await alice.post(f"{URL}/{first}/accept", json={"version": 1})
    assert again.json()["error"]["code"] == "event_proposal.version_conflict"
    decided = await alice.post(f"{URL}/{first}/accept", json={"version": 2})
    assert decided.status_code == 409
    assert decided.json()["error"]["code"] == "event_proposal.decided"
    rejected = await alice.post(f"{URL}/{second}/reject", json={"version": 1})
    assert rejected.status_code == 200 and rejected.json()["state"] == "rejected"
    late = await alice.post(f"{URL}/{second}/accept", json={"version": 2})
    assert late.json()["error"]["code"] == "event_proposal.decided"
    states = {p.id: p.state for p in await proposals(bench.session)}
    assert states == {first: EventProposalState.ACCEPTED, second: EventProposalState.REJECTED}
    assert (await alice.get(URL)).json()["items"] == []


async def test_proposals_are_paginated_and_only_their_persons(
    bench: Bench, make_space: MakeSpace
) -> None:
    s = await team(bench, make_space, members=("alice", "bob"), name="S")
    channel = (await channel_in(bench, s.space)).id
    for_alice = await ctx_in(bench, channel)
    mine = [made_id(await propose(for_alice, s.calendar["id"], title=f"T{n}")) for n in range(3)]
    later = {"starts_at": "2027-01-10T10:00:00+01:00", "ends_at": "2027-01-10T11:00:00+01:00"}
    mine.append(made_id(await propose(for_alice, s.calendar["id"], **later)))
    bobs = made_id(await propose(await ctx_in(bench, channel, who="bob"), s.calendar["id"]))
    alice = bench.people.alice
    first = (await alice.get(URL, params={"limit": 2})).json()
    rest = (await alice.get(URL, params={"limit": 2, "cursor": first["next_cursor"]})).json()
    assert [p["id"] for p in first["items"] + rest["items"]] == [str(i) for i in mine]
    assert rest["next_cursor"] is None
    december = {"from": "2026-12-01T00:00:00Z", "to": "2027-01-01T00:00:00Z"}
    in_december = (await alice.get(URL, params=december)).json()["items"]
    assert [p["id"] for p in in_december] == [str(i) for i in mine[:3]]
    assert [p["id"] for p in (await bench.people.bob.get(URL)).json()["items"]] == [str(bobs)]
    for client in (alice, bench.people.admin):  # anyone else's: like an unknown id
        for answer in (
            await client.get(f"{URL}/{bobs}"),
            await client.post(f"{URL}/{bobs}/accept", json={"version": 1}),
            await client.post(f"{URL}/{bobs}/reject", json={"version": 1}),
        ):
            assert answer.status_code == 404
            assert answer.json()["error"]["code"] == "event_proposal.not_found"
    unknown = await alice.get(f"{URL}/{uuid.uuid4()}")
    assert unknown.json()["error"]["code"] == "event_proposal.not_found"


async def test_an_archived_calendars_proposals_leave_the_list_and_the_activity(
    bench: Bench, make_space: MakeSpace
) -> None:
    """Review R19-9: a proposal for a calendar archived since is offered nowhere (it could
    never be accepted) and simply expires."""
    s = await team(bench, make_space, name="S")
    proposal_id = made_id(await propose(await ctx_in(bench), s.calendar["id"]))
    alice = bench.people.alice
    assert [p["id"] for p in (await alice.get(URL)).json()["items"]] == [str(proposal_id)]
    assert len(await _activity(alice)) == 1
    calendar = await bench.session.get(Calendar, uuid.UUID(s.calendar["id"]))
    assert calendar is not None
    calendar.archived_at = datetime.now(UTC)
    await bench.session.flush()
    assert (await alice.get(URL)).json()["items"] == []
    assert await _activity(alice) == []
    [stored] = await proposals(bench.session)
    assert stored.state == EventProposalState.OPEN


async def test_a_decision_tells_her_other_tabs_that_her_activity_changed(
    bench: Bench, make_space: MakeSpace
) -> None:
    """Review R19-11: the entry and the calendar's strip go in every tab of hers
    (`activity.changed`, ids only, for her alone)."""
    s = await team(bench, make_space, name="S")
    ctx = await ctx_in(bench)
    first = made_id(await propose(ctx, s.calendar["id"]))
    second = made_id(await propose(ctx, s.calendar["id"], title="Zweiter"))
    alice = bench.people.alice
    assert (await alice.post(f"{URL}/{first}/accept", json={"version": 1})).status_code == 200
    assert (await alice.post(f"{URL}/{second}/reject", json={"version": 1})).status_code == 200
    stmt = select(EventOutbox).where(EventOutbox.type == "activity.changed")
    told = (await bench.session.scalars(stmt)).all()
    me = bench.people.id("alice")
    assert [row.payload for row in told] == [{"user_id": me}, {"user_id": me}]


async def test_a_decided_proposal_is_read_by_its_id_with_the_event_it_made(
    bench: Bench, make_space: MakeSpace
) -> None:
    """Review M10c-A-6: `event_id` is read. Her decided proposals stay readable by id
    (state and the event made) until they go; the list holds open ones only; anyone
    else's stays 404."""
    s = await team(bench, make_space, members=("alice", "bob"), name="S")
    ctx = await ctx_in(bench)
    accepted = made_id(await propose(ctx, s.calendar["id"]))
    rejected = made_id(await propose(ctx, s.calendar["id"], title="Nein"))
    alice = bench.people.alice
    made = (await alice.post(f"{URL}/{accepted}/accept", json={"version": 1})).json()
    assert (await alice.post(f"{URL}/{rejected}/reject", json={"version": 1})).status_code == 200
    shown = (await alice.get(f"{URL}/{accepted}")).json()
    assert (shown["state"], shown["event_id"], shown["version"]) == ("accepted", made["id"], 2)
    no = (await alice.get(f"{URL}/{rejected}")).json()
    assert (no["state"], no["event_id"]) == ("rejected", None)
    assert (await alice.get(URL)).json()["items"] == []
    other = await bench.people.bob.get(f"{URL}/{accepted}")
    assert other.status_code == 404
    assert other.json()["error"]["code"] == "event_proposal.not_found"
