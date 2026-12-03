"""Plan M10 decision 20 and I18, task 19 (what goes outside): a linked calendar is the
data location `external`. `invite_external` (level 4, always a release) adds addresses
only to her event in a calendar linked both ways with Google; a run that read a space
whose policy keeps content inside writes nothing into a linked calendar, and what it
writes elsewhere is not copied out until a person changes it."""

import uuid
from dataclasses import replace

from app.modules.agents.repository import AgentRepository
from app.modules.agents.run_models import StopReason
from app.modules.agents.toolbox.calendar_write_checks import (
    LINKED_REFUSED,
    NOT_DELIVERED,
)
from app.modules.ai.models import AiPolicy
from app.modules.calendars.attendee_lists import Invitee, Kind
from app.modules.calendars.event_models import CalendarEvent
from app.modules.calendars.invitations import InvitationService
from app.modules.calendars.sync.local import person
from app.modules.calendars.sync.models import (
    LinkMode,
)
from app.modules.calendars.sync.remote_ids import copy_id
from tests.factories_agent_calendar import ctx_in, event_in, own_event, read_event
from tests.factories_agents import Bench
from tests.factories_calendar_sync import change, clock, drain
from tests.factories_calendar_writing import by_run, create, invite_external
from tests.factories_copies import (
    SINGLE,
    google_for,
    local_calendar,
    make_event,
    masters_in,
    synced,
    user_id,
)
from tests.factories_google import _google_stub, _oauth_stub, google_egress, google_stub, oauth_stub
from tests.factories_linked_google import google_event, link_of
from tests.factories_personal import pending
from tests.factories_spaces import MakeSpace
from tests.factories_tools import call
from tests.factories_writing import set_level
from tests.real_db import RealDb
from tests.support.clock import SettableClock
from tests.support.google_calendar_stub import GoogleStub
from tests.support.oauth_stub import OAuthStub
from tests.test_agent_calendar_writing import direct

__all__ = ["_google_stub", "_oauth_stub", "clock", "google_egress", "google_stub", "oauth_stub"]


async def invited_by_run(real_db: RealDb, event_id: uuid.UUID, who: uuid.UUID) -> None:
    """The run's tool invites her (`run_copy_out` false, as it wrote the event)."""
    async with real_db.database.session_factory() as session, session.begin():
        event = await session.get(CalendarEvent, event_id)
        assert event is not None
        await InvitationService(session).set_attendees(
            await person(session, event.organizer_id),
            event_id,
            [Invitee(Kind.USER, who)],
            version=event.version,
            run_copy_out=False,
        )
    await drain(real_db)


async def _addresses(bench: Bench, event_id: str) -> list[str]:
    items = (await bench.people.alice.get(f"/api/events/{event_id}/attendees")).json()["items"]
    return [a["email"] for a in items if a["type"] == "email"]


async def test_invite_external_needs_level_four_and_always_a_release(bench: Bench) -> None:
    """Even with `allow` in `agent_tool`, the call waits for her release, bound to the
    event, its version and the addresses."""
    _, event_id = await google_event(bench)
    await AgentRepository(bench.session, bench.agent.org_id).replace_tool_entries(
        bench.agent.id, {"invite_external": "allow"}
    )
    await set_level(bench, 3)
    body = {"event_id": event_id, "version": 1, "addresses": [{"email": "gast@example.org"}]}
    bench.stub.state.replies.extend([call("invite_external", **body), {"content": "Ok."}])
    await bench.say("Lade den Gast ein")
    assert await bench.run_next() == StopReason.COMPLETED  # not offered below level 4
    assert await pending(bench.people.alice) == []
    await set_level(bench, 4)
    bench.stub.state.replies.extend([call("invite_external", **body), {"content": "Ok."}])
    await bench.say("Lade den Gast ein")
    assert await bench.run_next() is None
    [approval] = await pending(bench.people.alice)
    assert approval["tool"] == "invite_external" and approval["personal"] is False
    assert approval["args"]["addresses"] == [{"email": "gast@example.org", "name": ""}]
    assert approval["summary"] == f"invite_external: event_id={event_id}"
    assert await _addresses(bench, event_id) == []
    r = await bench.people.alice.post(
        f"/api/approvals/{approval['id']}/decide",
        json={"decision": "approve", "version": approval["version"]},
    )
    assert r.status_code == 200, r.text
    assert await bench.run_next() == StopReason.COMPLETED
    assert await _addresses(bench, event_id) == ["gast@example.org"]


async def test_invite_external_needs_a_two_way_linked_google_calendar(
    bench: Bench, make_space: MakeSpace
) -> None:
    s = await direct(bench, make_space, name="S")
    ctx = await ctx_in(bench)  # alone with Alice
    plain = await own_event(bench, title="Lokal")
    assert (await invite_external(ctx, plain, 1, "gast@example.org")).text == NOT_DELIVERED
    team_event = await event_in(bench, s.calendar, title="Team")
    assert (await invite_external(ctx, team_event, 1, "gast@example.org")).text == NOT_DELIVERED
    calendar, event_id = await google_event(bench)
    row = await link_of(bench.session, calendar)
    row.mode = LinkMode.READ_ONLY
    await bench.session.flush()
    assert (await invite_external(ctx, event_id, 1, "gast@example.org")).text == NOT_DELIVERED
    row.mode = LinkMode.TWO_WAY
    await bench.session.flush()
    done = await invite_external(replace(ctx, released=True), event_id, 1, "gast@example.org")
    assert not done.failed, done.text
    assert await _addresses(bench, event_id) == ["gast@example.org"]


async def test_a_run_that_read_a_restricted_space_cannot_write_into_a_linked_calendar(
    bench: Bench, make_space: MakeSpace
) -> None:
    """The run read S, whose policy allows only `local` (the model's connection is
    `local`): nothing into her linked calendar, no address added; written elsewhere,
    the event keeps `copy_out = false`."""
    await bench.locate("local")
    s = await direct(bench, make_space, name="S")
    s.space.ai_policy = AiPolicy.RESTRICTED
    s.space.allowed_locations = ["local"]
    await bench.session.flush()
    calendar, theirs = await google_event(bench)
    ctx = await ctx_in(bench)
    released = replace(ctx, released=True)
    assert not (await create(released, calendar.id)).failed  # nothing read yet
    secret = await event_in(bench, s.calendar, title="Vertraulich")
    assert "Vertraulich" in (await read_event(released, secret)).text
    assert (await create(released, calendar.id)).text == LINKED_REFUSED
    refused = await invite_external(released, theirs, 1, "gast@example.org")
    assert refused.text == LINKED_REFUSED
    made = await create(released, s.calendar["id"], title="Folgetermin")
    assert not made.failed
    rows = {e.title: e.copy_out for e in await by_run(bench.session, ctx.run.id)}
    assert rows == {"Planung": True, "Folgetermin": False}


async def test_an_event_written_by_such_a_run_is_not_copied_out_until_a_person_changes_it(
    real_db: RealDb, google_egress: GoogleStub, oauth_stub: OAuthStub, clock: SettableClock
) -> None:
    """`copy_out = false` (as such a run writes it): neither the organiser's nor an
    invitee's copy target gets a copy; once a person changes it, both do."""
    organiser = await user_id(real_db, real_db.owner_email)
    anna = await user_id(real_db, real_db.member_email)
    olga = await google_for(real_db, google_egress, oauth_stub, clock, organiser, "olga@x.com")
    at = await google_for(real_db, google_egress, oauth_stub, clock, anna, "anna@x.com")
    event_id = await make_event(
        real_db,
        await local_calendar(real_db, organiser),
        organiser,
        "Vom Agenten",
        SINGLE,
        copy_out=False,
    )
    await invited_by_run(real_db, event_id, anna)
    for linked_at in (olga, at):  # a copy goes under its account's id (M10b-B-1)
        rid = copy_id(linked_at.account_id, event_id, 0)
        assert (await synced(real_db, google_egress, linked_at, clock)).outcome == "synced"
        assert rid not in masters_in(google_egress, linked_at.remote)
    await change(real_db, event_id, title="Von Olga geändert")
    for linked_at in (olga, at):
        rid = copy_id(linked_at.account_id, event_id, 0)
        await synced(real_db, google_egress, linked_at, clock)
        assert masters_in(google_egress, linked_at.remote)[rid]["summary"] == "Von Olga geändert"
