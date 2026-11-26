"""Module review M10a, area B (iCalendar and the outside): findings shown as failing
tests (`.superpowers/sdd/m10/review-m10a-m10arb.md`). Nothing here is fixed."""

import uuid
from datetime import timedelta
from typing import Any

import pytest
from httpx import AsyncClient
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import Database
from app.modules.calendars import ical_bounded
from app.modules.calendars.event_models import CalendarEvent
from app.modules.calendars.feed_models import CalendarFeed
from app.modules.calendars.lease_repository import claim
from app.modules.calendars.subscription_models import CalendarSubscription
from app.modules.calendars.subscriptions import SubscriptionService
from app.modules.users.models import User
from app.worker.calendar_fetch import LEASE, CalendarFetch
from tests.factories import MakeUser
from tests.factories_calendar import actor_of, new_event
from tests.factories_feeds import FEEDS, feeds_on, fetch, new_feed
from tests.factories_fetch_loop import T0, Team, row_of, subscribed, team
from tests.factories_ical import export_ics, ics, import_ics, vevent
from tests.factories_invitations import answer, attendees, invite, person, responses
from tests.factories_invitations import team as invitation_team
from tests.factories_spaces import MakeSpace
from tests.factories_subscriptions_api import Moderated, mirrored, subscribe
from tests.real_db import RealDb
from tests.support.clock import SettableClock
from tests.support.ics_stub import Answer, IcsStub

# M10a-B-1 ------------------------------------------------------------------------


async def test_a_file_that_renames_every_event_at_each_fetch_piles_up_no_tombstones(
    moderated: Moderated, session: AsyncSession
) -> None:
    """A source that makes fresh UIDs for the same events on every request (many
    generated feeds do; a hostile host can): each fetch ends every row and makes it
    anew. The ended rows stay as tombstones with their whole content for 30 days
    (`core/retention.py`), and every feed of the calendar writes each of them."""
    made = await subscribe(moderated.client, moderated.space.id)
    fetches, events = 4, 3
    for fetch_no in range(fetches):
        file = ics(
            *(vevent(f"{uuid.uuid4()}@gen.example", f"SUMMARY:Feiertag {n}") for n in range(events))
        )
        await mirrored(session, made["id"], file)
        del fetch_no
    stored = await session.scalar(
        select(func.count())
        .select_from(CalendarEvent)
        .where(CalendarEvent.calendar_id == uuid.UUID(made["calendar_id"]))
    )
    # an event whose UID left the file is deleted outright (ruling B-1): the calendar
    # holds the file's three events and nothing beside them
    assert stored == events, stored


# M10a-B-2 ------------------------------------------------------------------------


@pytest.mark.xfail(
    strict=True,
    reason=(
        "B-2 held (ruling: stop where a documented Task 7a decision says otherwise): "
        "task-7a-report.md, ruling 7 reads a single event's UTC start in the "
        "calendar's zone"
    ),
)
async def test_importing_ones_own_export_again_changes_nothing(
    make_client: Any, make_user: MakeUser, make_space: MakeSpace, session: AsyncSession
) -> None:
    """A single event kept in the zone `UTC` is written as an instant (`...Z`) and read
    back in the calendar's zone: importing the calendar's own export moves its zone,
    raises its SEQUENCE and, as a "time change", resets its people's answers."""
    at = await invitation_team(make_client, make_user, make_space)
    client = at.organiser_client
    event = await new_event(
        client,
        at.calendar["id"],
        title="Abstimmung",
        starts_at="2026-12-10T09:00:00Z",
        ends_at="2026-12-10T10:00:00Z",
        time_zone="UTC",
    )
    await invite(client, event, person(at.writer))
    assert (await answer(at.writer_client, event["id"], "accepted")).status_code == 200
    before = (await client.get(f"/api/events/{event['id']}")).json()

    result = await import_ics(
        client, at.calendar["id"], await export_ics(client, at.calendar["id"])
    )

    after = (await client.get(f"/api/events/{event['id']}")).json()
    assert responses(await attendees(client, event["id"])) == {str(at.writer.id): "accepted"}
    assert (after["time_zone"], after["version"]) == (before["time_zone"], before["version"])
    assert (result["updated"], result["unchanged"]) == (0, 1)


# M10a-B-3 ------------------------------------------------------------------------

FILE = ics(vevent("eins@example.com", "SUMMARY:Eins"))


@pytest.fixture
async def loop_team(real_db: RealDb, subscription_key: None, ics_egress: IcsStub) -> Team:
    return await team(real_db)


async def _titles(database: Database, calendar_id: uuid.UUID) -> list[str | None]:
    async with database.session_factory() as session:
        rows = await session.scalars(
            select(CalendarEvent.title).where(CalendarEvent.calendar_id == calendar_id)
        )
        return list(rows)


async def test_a_subscription_paused_right_after_its_claim_is_not_fetched(
    real_db: RealDb, loop_team: Team, ics_egress: IcsStub
) -> None:
    """The round claims (and commits), then reads what to fetch in a second
    transaction: a moderator's pause between the two is read as the row's own state
    (`to_fetch` takes the risen version and never looks at `paused_at`), so the
    paused subscription is fetched and written once more."""
    clock = SettableClock(T0)
    ics_egress.state.serve("/a.ics", Answer(body=FILE))
    sub = await subscribed(real_db, loop_team, ics_egress, "/a.ics", clock)
    database = real_db.database
    async with database.session_factory() as session, session.begin():
        [(claimed, until, version)] = await claim(
            session, CalendarSubscription, now=clock.now(), lease=LEASE, limit=2
        )
    async with database.session_factory() as session:
        owner = await session.get(User, loop_team.owner_id)
        assert owner is not None
        await SubscriptionService(session, clock).update(
            await actor_of(session, owner), sub.id, 1, paused=True
        )
        await session.commit()

    await CalendarFetch(database, clock=clock, paused=lambda: False).one(claimed, until, version)

    assert (await row_of(real_db, sub.id)).paused_at is not None
    assert ics_egress.state.requests("/a.ics") == []
    assert await _titles(database, sub.calendar_id) == []


# M10a-B-4 ------------------------------------------------------------------------


async def test_a_person_made_a_guest_gets_no_feed_back_with_her_role(
    session: AsyncSession,
    owner: AsyncClient,
    member_client: AsyncClient,
    member: User,
    client: AsyncClient,
) -> None:
    """Deactivating a person and switching feeds off end the feeds for good (decision
    11: no token comes back). A demotion to guest takes `calendar.feed` too, but the
    feed stays live: listed as running while every fetch answers 401, counted toward
    her ten, and working again with the old token the day her role returns."""
    await feeds_on(owner)
    made = await new_feed(member_client)
    assert (await fetch(client, made["id"], made["secret"])).status_code == 200

    version = member.version

    async def role(name: str) -> None:
        nonlocal version
        r = await owner.patch(
            f"/api/admin/users/{member.id}", json={"system_role": name, "version": version}
        )
        assert r.status_code == 200, r.text
        version = r.json()["version"]

    await role("guest")
    assert (await fetch(client, made["id"], made["secret"])).status_code == 401
    row = await session.get(CalendarFeed, uuid.UUID(made["id"]), populate_existing=True)
    assert row is not None
    listed = (await member_client.get(FEEDS)).json()["items"]
    await role("member")
    again = await fetch(client, made["id"], made["secret"])
    assert (row.revoked_at is not None, listed[0]["revoked_at"] is not None) == (True, True)
    assert again.status_code == 401


# M10a-B-5 ------------------------------------------------------------------------


async def test_an_event_in_a_doubled_hour_is_at_one_instant_on_every_path(
    make_client: Any, make_user: MakeUser, make_space: MakeSpace
) -> None:
    """25 October 2026, 02:30 in Berlin happens twice. An event sent at the second
    (01:30Z) is stored and answered at 01:30Z, but its series is the wall time 02:30,
    which every expansion reads as the first (00:30Z): the window, the export and the
    feeds show it an hour before the event's own row does."""
    at = await invitation_team(make_client, make_user, make_space)
    client = at.organiser_client
    event = await new_event(
        client,
        at.calendar["id"],
        title="Zweite Stunde",
        starts_at="2026-10-25T01:30:00Z",
        ends_at="2026-10-25T02:00:00Z",
        time_zone="Europe/Berlin",
    )
    read = (await client.get(f"/api/events/{event['id']}")).json()
    params = {"from": "2026-10-24T00:00:00Z", "to": "2026-10-26T00:00:00Z"}
    listed = (await client.get("/api/calendar/events", params=params)).json()
    [shown] = [o for o in listed["items"] if o["event_id"] == event["id"]]
    assert (shown["start"], shown["end"]) == (read["starts_at"], read["ends_at"])


# M10a-B-6 ------------------------------------------------------------------------


async def test_a_file_answered_unchanged_without_an_etag_is_not_read_again(
    real_db: RealDb, loop_team: Team, ics_egress: IcsStub, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Many servers send no ETag. The same bytes are then read in a child process and
    written event by event at every fetch (about 10 ms an event even when nothing
    changed: a 5,000-event file holds the process's one write slot for about a minute
    every hour). Nothing remembers what the last fetch read."""
    clock = SettableClock(T0)
    ics_egress.state.serve("/a.ics", Answer(body=FILE))  # no ETag
    sub = await subscribed(real_db, loop_team, ics_egress, "/a.ics", clock)
    parses = 0
    parse = ical_bounded.parse_bounded

    async def counted(*args: Any, **kw: Any) -> Any:
        nonlocal parses
        parses += 1
        return await parse(*args, **kw)

    monkeypatch.setattr(ical_bounded, "parse_bounded", counted)
    loop = CalendarFetch(real_db.database, clock=clock, paused=lambda: False)
    await loop.round()
    assert (await row_of(real_db, sub.id)).fetched_at == T0
    clock.advance(timedelta(hours=2))
    await loop.round()
    assert len(ics_egress.state.requests("/a.ics")) == 2
    assert parses == 1
