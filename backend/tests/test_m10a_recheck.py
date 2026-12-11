"""Re-check of the M10a module review's fix waves (`recheck-m10a.md`): each test fails
as written and names its finding. Nothing is fixed here."""

import uuid
from typing import Any

from httpx import AsyncClient
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from uuid_utils.compat import uuid7

from app.core.config import get_settings
from app.modules.calendars.event_models import CalendarEvent
from app.modules.calendars.feed_models import CalendarFeed
from tests.factories import MakeUser
from tests.factories_calendar import new_calendar, new_event, window
from tests.factories_feeds import (  # noqa: F401 (a fixture)
    AddressClient,
    address_client,
    feeds_on,
    fetch,
    new_feed,
)
from tests.factories_ical import export_ics, ics, import_ics, vevent
from tests.factories_invitations import team
from tests.factories_spaces import MakeSpace
from tests.factories_subscriptions_api import Moderated, mirrored, subscribe

# RC-M10a-1 -----------------------------------------------------------------------


def _moved(uid: str, day: int) -> str:
    """An override of the daily series `uid`: the occurrence of `day` December, moved
    to the afternoon."""
    return vevent(
        uid,
        f"RECURRENCE-ID;TZID=Europe/Berlin:202612{day:02d}T100000",
        f"SUMMARY:Verlegt {day}",
        start=f"202612{day:02d}T150000",
    )


async def test_a_file_that_moves_other_occurrences_at_each_fetch_piles_up_no_tombstones(
    moderated: Moderated, session: AsyncSession
) -> None:
    """B-1 was fixed for a UID that leaves the file. A source that keeps its UIDs and
    names other exceptions at every request (a generated feed, or a hostile host) has
    the same effect by another way: `import_rows.update` makes every override the file
    no longer holds a tombstone, kept with its content for 30 days."""
    made = await subscribe(moderated.client, moderated.space.id)
    uid = "serie@gen.example"
    series = vevent(uid, "SUMMARY:Daily", "RRULE:FREQ=DAILY;COUNT=28", start="20261201T100000")
    fetches, overrides = 4, 3
    for fetch_no in range(fetches):
        days = range(1 + fetch_no * overrides, 1 + (fetch_no + 1) * overrides)
        await mirrored(session, made["id"], ics(series, *(_moved(uid, day) for day in days)))
    stored = await session.scalar(
        select(func.count())
        .select_from(CalendarEvent)
        .where(CalendarEvent.calendar_id == uuid.UUID(made["calendar_id"]))
    )
    # the mirror holds what the file holds: the series and its three exceptions
    assert stored == 1 + overrides, stored


# RC-M10a-2 -----------------------------------------------------------------------


async def test_five_stale_fetches_from_an_address_do_not_lock_its_other_feeds(
    owner: AsyncClient,
    member_client: AsyncClient,
    address_client: AddressClient,  # noqa: F811
) -> None:
    """The sign-in's design: five wrong passwords lock one account for one address;
    the address alone has its own, wider limit (`login_ip_rate_limit_per_minute`, 30),
    so a colleague behind the same address still signs in. The feeds' new per-address
    limit uses the account's five: five fetches of feeds that no longer exist (a
    revoked feed a client still asks for, anyone behind the same NAT) answer 401 to
    every right token from that address."""
    await feeds_on(owner)
    made = await new_feed(member_client)
    office = await address_client("203.0.113.7")
    settings = get_settings()
    assert settings.login_rate_limit_per_minute < settings.login_ip_rate_limit_per_minute
    for _ in range(settings.login_rate_limit_per_minute):
        assert (await fetch(office, uuid7(), "herd_cal_old")).status_code == 401
    assert (await fetch(office, made["id"], made["secret"])).status_code == 200


# RC-M10a-3 -----------------------------------------------------------------------


async def test_removing_a_subscription_ends_the_feeds_of_its_calendar(
    owner: AsyncClient, moderated: Moderated, session: AsyncSession
) -> None:
    """The ruled nit "archiving a calendar ends its feeds" holds for
    `CalendarService.archive` only. `SubscriptionService.remove` archives the calendar
    itself, and its feeds stay live: listed as running, counted toward the ten."""
    await feeds_on(owner)
    made = await subscribe(moderated.client, moderated.space.id)
    feed = await new_feed(moderated.client, calendar_id=made["calendar_id"])
    gone = await moderated.client.delete(
        f"/api/calendar-subscriptions/{made['id']}", params={"version": made["version"]}
    )
    assert gone.status_code == 204, gone.text
    row = await session.get(CalendarFeed, feed["id"], populate_existing=True)
    assert row is not None and row.revoked_at is not None


# RC-M10a-4 -----------------------------------------------------------------------


async def test_an_exported_second_pass_event_is_imported_at_its_instant(
    make_client: Any, make_user: MakeUser, make_space: MakeSpace
) -> None:
    """B-5 writes a single event in the second pass of a doubled hour as its instant
    (`DTSTART:20271031T013000Z`). B-2 keeps that instant only over a stored row. Read
    as a new row (another calendar, or the same one after the event was deleted: a
    backup put back) the instant becomes the calendar zone's wall time 02:30, which is
    stored as its first pass: the event comes back an hour early. The reader already
    carries the instant (`utc_start`)."""
    at = await team(make_client, make_user, make_space)
    client = at.organiser_client
    event = await new_event(
        client,
        at.calendar["id"],
        title="Zweite Stunde",
        starts_at="2027-10-31T01:30:00Z",
        ends_at="2027-10-31T02:00:00Z",
        time_zone="Europe/Berlin",
    )
    exported = await export_ics(client, at.calendar["id"])
    other = await new_calendar(client, at.calendar["space_id"], name="Zurück")
    assert (await import_ics(client, other["id"], exported))["created"] == 1
    night = ("2027-10-30T00:00:00Z", "2027-11-01T00:00:00Z")
    [shown] = [o for o in await window(client, *night) if o["calendar_id"] == other["id"]]
    assert (shown["start"], shown["end"]) == (event["starts_at"], event["ends_at"])
