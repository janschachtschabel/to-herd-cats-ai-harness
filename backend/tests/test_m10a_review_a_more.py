"""M10a module review, area A (the calendar core), continued: reminders reckoned from
the rows as stored (A-5) and the one rule of which agents an asker may name (A-7)."""

import uuid
from typing import Any

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.agents.models import AgentStatus
from app.modules.calendars.event_models import CalendarEvent
from app.modules.calendars.reminder_models import CalendarEventReminder
from tests.factories import MakeUser
from tests.factories_agents import Bench, make_agent
from tests.factories_calendar import new_calendar, new_event
from tests.factories_freebusy import DAY
from tests.factories_invitations import put_attendees, team
from tests.factories_reminders import at, clock, remind
from tests.factories_spaces import MakeSpace
from tests.support.clock import SettableClock
from tests.test_personal_agents import created

__all__ = ["clock"]


async def test_m10a_a_5_a_zone_change_reckons_from_the_rows_as_stored(
    make_client: Any,
    make_user: MakeUser,
    make_space: MakeSpace,
    session: AsyncSession,
    clock: SettableClock,
) -> None:
    """A zone change reads the all-day rows, then waits for their reminders, which a
    write may hold and commit new days meanwhile. Reckoning must read the rows as now
    stored, not as the session first held them (here: a row the session holds, moved
    by another connection's write)."""
    t = await team(make_client, make_user, make_space)  # the calendar: Europe/Berlin
    event = await new_event(
        t.organiser_client,
        t.calendar["id"],
        starts_at=None,
        ends_at=None,
        time_zone=None,
        all_day=True,
        first_day="2026-11-24",
        last_day="2026-11-24",
    )
    await remind(t.reader_client, event["id"], 60)
    event_id = uuid.UUID(event["id"])
    held = await session.get(CalendarEvent, event_id)  # the session holds the row
    assert held is not None
    moved = {
        "starts_at": at("2026-11-28T00:00Z"),
        "ends_at": at("2026-11-29T00:00Z"),
        "recurs_until": at("2026-11-29T00:00Z"),
    }
    await session.execute(  # as another connection's committed write
        update(CalendarEvent)
        .where(CalendarEvent.id == event_id)
        .values(**moved)
        .execution_options(synchronize_session=False)
    )
    r = await t.organiser_client.patch(
        f"/api/calendars/{t.calendar['id']}",
        json={"time_zone": "America/New_York", "version": t.calendar["version"]},
    )
    assert r.status_code == 200, r.text
    reminder = await session.scalar(
        select(CalendarEventReminder).where(CalendarEventReminder.event_id == event_id)
    )
    assert reminder is not None
    assert reminder.occurs_at == at("2026-11-28T05:00Z")  # midnight in New York


async def test_m10a_a_7_directory_invitations_and_free_busy_name_the_same_agents(
    bench: Bench, make_space: MakeSpace, session: AsyncSession
) -> None:
    """One rule (`DirectoryRepository.nameable_agents`): not a draft, not someone else's
    personal agent; the same for the picker, an invitation and free/busy."""
    alice = bench.people.users["alice"]
    draft = await make_agent(session, bench.people, bench.connection.id, name="Dora")
    draft.status = AgentStatus.DRAFT
    await session.flush()
    mine = await created(bench.people.alice, status="active", name="Mia")
    bobs = await created(bench.people.bob, status="active", name="Bea")
    candidates = {str(bench.agent.id), str(draft.id), mine["id"], bobs["id"]}
    expected = {str(bench.agent.id), mine["id"]}
    listed = await bench.people.alice.get("/api/directory", params={"type": "agent", "limit": 100})
    assert listed.status_code == 200, listed.text
    assert {e["id"] for e in listed.json()["items"]} & candidates == expected
    space = await make_space("team", members=[(alice, "moderator")])
    calendar = await new_calendar(bench.people.alice, space.id, "Team")
    invitable = set()
    for agent_id in sorted(candidates):
        event = await new_event(bench.people.alice, calendar["id"])
        r = await put_attendees(
            bench.people.alice, event, [{"type": "agent", "id": agent_id}], event["version"]
        )
        assert r.status_code in (200, 422), r.text
        invitable |= {agent_id} if r.status_code == 200 else set()
    assert invitable == expected
    r = await bench.people.alice.post(
        "/api/calendar/freebusy",
        json={"people": sorted(candidates), "start": DAY[0], "end": DAY[1]},
    )
    assert r.status_code == 200, r.text
    assert {p["person_id"] for p in r.json()["people"]} == expected
