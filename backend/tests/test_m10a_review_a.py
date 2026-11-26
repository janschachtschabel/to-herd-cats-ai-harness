"""M10a module review, area A (the calendar core): findings shown as failing tests."""

import uuid
from typing import Any

from httpx import AsyncClient
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.principal import PrincipalType
from app.modules.agents.models import AgentStatus
from app.modules.calendars.event_models import CalendarEvent
from app.modules.calendars.models import Calendar, CalendarKind
from app.modules.calendars.reminder_models import CalendarEventReminder
from tests.factories import MakeUser
from tests.factories_agents import Bench, make_agent
from tests.factories_calendar import logged_in, new_calendar, new_event
from tests.factories_freebusy import DAY, busy, personal_calendar
from tests.factories_invitations import attendees, invite, person, put_attendees, team
from tests.factories_reminders import at, clock, remind
from tests.factories_spaces import MakeSpace, personal_space_of
from tests.factories_subscriptions_api import mirrored, subscribe
from tests.support.clock import SettableClock
from tests.test_personal_agents import created

__all__ = ["clock"]

BUSY_FILE = b"""BEGIN:VCALENDAR
VERSION:2.0
PRODID:-//test//EN
BEGIN:VEVENT
UID:abo-1@example.com
DTSTAMP:20261101T000000Z
DTSTART:20261123T090000Z
DTEND:20261123T100000Z
SUMMARY:Aus dem Abo
END:VEVENT
END:VCALENDAR
"""


async def test_m10a_a_1_a_subscribed_event_makes_nobody_busy(
    make_client: Any,
    make_user: MakeUser,
    session: AsyncSession,
    subscription_key: None,
) -> None:
    """docs/KALENDER.md, CLAUDE.md and `subscription_import.py` say a subscription's
    events make nobody busy (the system organises them). Free/busy's first rule, every
    busy event of one's personal space, does not know the calendar's kind."""
    owner, asker = await make_user(), await make_user()
    client = await logged_in(make_client, owner)
    own = await personal_space_of(session, owner)
    made = await subscribe(client, own.id)
    await mirrored(session, made["id"], BUSY_FILE)
    asking = await logged_in(make_client, asker)
    assert (await busy(asking, [owner], *DAY))[str(owner.id)] == []


async def test_m10a_a_1_b_a_linked_calendar_in_a_personal_space_makes_its_owner_busy(
    make_client: Any, make_user: MakeUser, session: AsyncSession
) -> None:
    """Decision 4's „auch gespiegelte“ are linked (`external`) calendars: their events
    make the owner of the personal space busy whoever organises them."""
    owner, asker = await make_user(), await make_user()
    client = await logged_in(make_client, owner)
    own = uuid.UUID(await personal_calendar(client, session, owner))
    made = await new_event(
        client, str(own), starts_at="2026-11-23T09:00:00Z", ends_at="2026-11-23T10:00:00Z"
    )
    await session.execute(
        update(Calendar).where(Calendar.id == own).values(kind=CalendarKind.EXTERNAL)
    )
    await session.execute(
        update(CalendarEvent)
        .where(CalendarEvent.id == uuid.UUID(made["id"]))
        .values(organizer_type=PrincipalType.SYSTEM, organizer_id=uuid.UUID(int=0))
    )
    asking = await logged_in(make_client, asker)
    found = await busy(asking, [owner], *DAY)
    assert found[str(owner.id)] == [("2026-11-23T09:00:00Z", "2026-11-23T10:00:00Z")]


async def test_m10a_a_2_a_series_attendee_change_is_a_change_of_the_override(
    make_client: Any, make_user: MakeUser, make_space: MakeSpace
) -> None:
    """A series' attendee change rewrites its overrides' lists but leaves their
    versions: a list of an override sent at the version read before overwrites what
    the series' change put there, without a 409 (hard rule 6)."""
    t = await team(make_client, make_user, make_space)
    extra = await make_user()
    series = await new_event(
        t.organiser_client, t.calendar["id"], title="Jour fixe", rrule="FREQ=WEEKLY;COUNT=4"
    )
    series = await invite(t.organiser_client, series, person(t.reader))
    r = await t.organiser_client.patch(
        f"/api/events/{series['id']}",
        params={"scope": "this", "occurrence": "2026-11-30T10:00:00"},
        json={"version": series["version"], "title": "Anders"},
    )
    assert r.status_code == 200, r.text
    override = r.json()["event"]
    opened = override["version"]  # someone opens the override's attendees: [reader]
    # Meanwhile the series gains a person, who reaches the override too.
    await invite(t.organiser_client, series, person(t.reader), person(t.outsider))
    listed = await attendees(t.organiser_client, override["id"])
    assert {a["principal_id"] for a in listed} == {str(t.reader.id), str(t.outsider.id)}
    # The list as opened, plus one: it knows nothing of the person added meanwhile.
    stale = await put_attendees(
        t.organiser_client, override, [person(t.reader), person(extra)], opened
    )
    assert stale.status_code == 409, stale.text


async def test_m10a_a_2_b_an_override_the_series_change_leaves_keeps_its_version(
    make_client: Any, make_user: MakeUser, make_space: MakeSpace
) -> None:
    """Only an override whose list the series' change alters is raised: an open form of
    another occurrence stays valid."""
    t = await team(make_client, make_user, make_space)
    series = await new_event(
        t.organiser_client, t.calendar["id"], title="Jour fixe", rrule="FREQ=WEEKLY;COUNT=4"
    )
    series = await invite(t.organiser_client, series, person(t.reader))
    r = await t.organiser_client.patch(
        f"/api/events/{series['id']}",
        params={"scope": "this", "occurrence": "2026-11-30T10:00:00"},
        json={"version": series["version"], "title": "Ohne Leser"},
    )
    assert r.status_code == 200, r.text
    override = await invite(t.organiser_client, r.json()["event"])  # nobody comes to it
    await invite(t.organiser_client, series)  # the reader goes: nothing to take off here
    after = (await t.organiser_client.get(f"/api/events/{override['id']}")).json()
    assert after["version"] == override["version"]


async def _patch(client: AsyncClient, event_id: str, params: dict[str, str], **body: Any) -> Any:
    version = (await client.get(f"/api/events/{event_id}")).json()["version"]
    r = await client.patch(
        f"/api/events/{event_id}", params=params, json={"version": version, **body}
    )
    assert r.status_code == 200, r.text
    return r.json()["event"]


async def test_m10a_a_3_an_occurrence_made_private_on_its_own_stays_private(
    make_client: Any, make_user: MakeUser, make_space: MakeSpace
) -> None:
    """`series_reach.spread` tells "the override followed the series" by comparing
    values. An occurrence its organiser made private on its own holds the series'
    value once the series is private too, so making the series public again makes
    that occurrence public: its title reaches every reader of the calendar."""
    t = await team(make_client, make_user, make_space)
    series = await new_event(
        t.organiser_client, t.calendar["id"], title="Jour fixe", rrule="FREQ=WEEKLY;COUNT=4"
    )
    secret = await _patch(
        t.organiser_client,
        series["id"],
        {"scope": "this", "occurrence": "2026-11-30T10:00:00"},
        title="GEHEIM Trennungsgespraech",
        visibility="private",
    )
    seen = (await t.reader_client.get(f"/api/events/{secret['id']}")).json()
    assert seen["redacted"] is True and seen["title"] is None
    # The series private for a while, then public again.
    await _patch(t.organiser_client, series["id"], {"scope": "all"}, visibility="private")
    await _patch(t.organiser_client, series["id"], {"scope": "all"}, visibility="default")
    after = (await t.reader_client.get(f"/api/events/{secret['id']}")).json()
    assert after["redacted"] is True, after
    assert after["title"] is None


async def test_m10a_a_4_a_series_change_does_not_answer_by_a_private_override_s_content(
    make_client: Any, make_user: MakeUser, make_space: MakeSpace
) -> None:
    """`spread` reaches an override whose field equals the series' old value, and a
    reached override the writer sees only as busy refuses the whole change (403
    `event.private`). A writer who sets the series' title to a guess first so learns
    whether a private override holds exactly that title: 403 if it does, 200 if not."""
    t = await team(make_client, make_user, make_space)
    series = await new_event(
        t.organiser_client, t.calendar["id"], title="Jour fixe", rrule="FREQ=WEEKLY;COUNT=4"
    )
    await _patch(
        t.organiser_client,
        series["id"],
        {"scope": "this", "occurrence": "2026-11-30T10:00:00"},
        title="GEHEIM Kandidat B",
        visibility="private",
    )
    answers = {}
    for guess in ("GEHEIM Kandidat A", "GEHEIM Kandidat B"):
        await _patch(t.writer_client, series["id"], {"scope": "all"}, title=guess)
        version = (await t.writer_client.get(f"/api/events/{series['id']}")).json()["version"]
        r = await t.writer_client.patch(
            f"/api/events/{series['id']}",
            params={"scope": "all"},
            json={"version": version, "title": "Jour fixe"},
        )
        answers[guess] = r.status_code
        if r.status_code != 200:  # leave the guess behind for the next round
            await _patch(t.organiser_client, series["id"], {"scope": "all"}, title="Jour fixe")
    assert answers["GEHEIM Kandidat A"] == answers["GEHEIM Kandidat B"], answers


async def test_m10a_a_3_b_an_occurrence_cancelled_on_its_own_stays_cancelled(
    make_client: Any, make_user: MakeUser, make_space: MakeSpace
) -> None:
    """Calling the series off reaches every occurrence; confirming it again reaches
    none that is cancelled (fail-closed, ruling A-3)."""
    t = await team(make_client, make_user, make_space)
    series = await new_event(
        t.organiser_client, t.calendar["id"], title="Jour fixe", rrule="FREQ=WEEKLY;COUNT=4"
    )
    off = await _patch(
        t.organiser_client,
        series["id"],
        {"scope": "this", "occurrence": "2026-11-30T10:00:00"},
        status="cancelled",
    )
    await _patch(t.organiser_client, series["id"], {"scope": "all"}, status="cancelled")
    await _patch(t.organiser_client, series["id"], {"scope": "all"}, status="confirmed")
    after = (await t.organiser_client.get(f"/api/events/{off['id']}")).json()
    assert after["status"] == "cancelled"


async def test_m10a_a_4_b_content_passes_over_an_override_the_writer_sees_busy(
    make_client: Any, make_user: MakeUser, make_space: MakeSpace
) -> None:
    """A private override that followed the series' content keeps it when a writer who
    sees it only as busy changes the series (200, not 403); its organiser's change,
    who sees it in full, reaches it."""
    t = await team(make_client, make_user, make_space)
    series = await new_event(
        t.organiser_client,
        t.calendar["id"],
        title="Jour fixe",
        location="Raum 1",
        rrule="FREQ=WEEKLY;COUNT=4",
    )
    hidden = await _patch(
        t.organiser_client,
        series["id"],
        {"scope": "this", "occurrence": "2026-11-30T10:00:00"},
        visibility="private",
    )
    version = (await t.writer_client.get(f"/api/events/{series['id']}")).json()["version"]
    for dry_run in ("true", "false"):
        r = await t.writer_client.patch(
            f"/api/events/{series['id']}",
            params={"scope": "all", "dry_run": dry_run},
            json={"version": version, "title": "Neu", "location": "Raum 2", "busy": False},
        )
        assert r.status_code == 200, r.text
    kept = (await t.organiser_client.get(f"/api/events/{hidden['id']}")).json()
    assert (kept["title"], kept["location"], kept["busy"]) == ("Jour fixe", "Raum 1", True)
    assert kept["version"] == hidden["version"]
    await _patch(t.organiser_client, series["id"], {"scope": "all"}, location="Raum 1")
    await _patch(t.organiser_client, series["id"], {"scope": "all"}, location="Raum 3")
    reached = (await t.organiser_client.get(f"/api/events/{hidden['id']}")).json()
    assert reached["location"] == "Raum 3"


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
