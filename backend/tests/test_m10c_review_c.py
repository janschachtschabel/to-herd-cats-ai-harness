"""Whole-M10 review, area C: proofs (each fails at 7f7bb27)."""

from typing import Any

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.outbox import EventOutbox
from app.modules.calendars.event_models import CalendarEvent
from tests.factories import MakeUser
from tests.factories_calendar import new_event
from tests.factories_ical import ics, vevent
from tests.factories_invitations import calendar_handlers, invite, person, team
from tests.factories_spaces import MakeSpace
from tests.factories_subscriptions_api import Moderated, mirrored, subscribe

HOLIDAY = vevent("frei@example.com", "SUMMARY:Feiertag", start="20261125T100000")


async def test_c2_a_removed_subscription_leaves_no_mirrored_content_behind(
    moderated: Moderated, session: AsyncSession
) -> None:
    """M10c-C-2: removing a subscription archives its calendar and deletes the address,
    but every mirrored event stays in `calendar_event` for good: an archived calendar
    is 404 for everyone, there is no un-archive, and no retention rule ever removes its
    rows (M10a B-1 ruled "no content kept" for a subscription's events; unlinking a
    linked calendar with "remove" deletes its events before it archives)."""
    made = await subscribe(moderated.client, moderated.space.id)
    await mirrored(session, made["id"], ics(HOLIDAY))
    base = f"/api/calendar-subscriptions/{made['id']}"
    now = (await moderated.client.get(base)).json()
    gone = await moderated.client.delete(base, params={"version": now["version"]})
    assert gone.status_code == 204, gone.text
    left = await session.scalar(
        select(func.count())
        .select_from(CalendarEvent)
        .where(CalendarEvent.calendar_id == made["calendar_id"])
    )
    assert left == 0


async def test_c3_archiving_a_calendar_tells_the_people_invited_to_its_events(
    make_client: Any, make_user: MakeUser, make_space: MakeSpace, session: AsyncSession
) -> None:
    """M10c-C-3: an invitee from outside the space loses a meeting she accepted when a
    moderator archives its calendar, and nothing tells her: the event is 404, her
    invitation leaves the activity (`activity_calendar.seen` hides an archived
    calendar's entries), and no cancellation takes its place. Deleting or cancelling
    the same event tells her (Task 4, decision 7).

    Ruled (rulings-m10c C-2/C-3, the review's option 1): archiving empties the calendar
    as unlinking with „entfernen“ does, so her invitation goes with its event and she is
    told her activity changed (`activity.changed`, ids only, for her alone). The last
    assertion was adjusted to that ruling: the review's draft asked for an entry left
    in her activity."""
    t = await team(make_client, make_user, make_space)
    made = await new_event(t.organiser_client, t.calendar["id"], title="Planung")
    await invite(t.organiser_client, made, person(t.outsider))
    await calendar_handlers(session)
    before = (await t.outsider_client.get("/api/activity", params={"limit": 100})).json()
    assert [e["reason"] for e in before["items"]] == ["invitation"]
    calendar = (await t.organiser_client.get("/api/calendars")).json()["items"]
    [listed] = [c for c in calendar if c["id"] == t.calendar["id"]]
    told = select(func.count()).where(
        EventOutbox.type == "activity.changed", EventOutbox.subject_id == t.outsider.id
    )
    told_before = await session.scalar(told)
    gone = await t.organiser_client.delete(
        f"/api/calendars/{t.calendar['id']}", params={"version": listed["version"]}
    )
    assert gone.status_code == 204, gone.text
    await calendar_handlers(session)
    assert (await t.outsider_client.get(f"/api/events/{made['id']}")).status_code == 404
    after = (await t.outsider_client.get("/api/activity", params={"limit": 100})).json()
    assert after["items"] == []  # the invitation went with its event
    assert await session.scalar(told) == (told_before or 0) + 1, "nothing tells the invitee"


async def test_c4_a_change_of_a_calendar_itself_is_announced_live(
    make_client: Any, make_user: MakeUser, make_space: MakeSpace, session: AsyncSession
) -> None:
    """M10c-C-4: `docs/KALENDER.md` says a calendar's change reloads the members'
    pages (`calendar.changed`), and the frontend invalidates the calendar lists on it,
    but only `calendar_event.*` and `calendar.emptied` are ever emitted: renaming,
    re-zoning or archiving a calendar (and making one) writes no outbox event at all,
    so another member's open page keeps the old list, and an archived calendar's
    events, until she reloads."""
    t = await team(make_client, make_user, make_space)
    before = await session.scalar(select(func.count()).select_from(EventOutbox))
    renamed = await t.organiser_client.patch(
        f"/api/calendars/{t.calendar['id']}",
        json={"name": "Neu", "version": t.calendar["version"]},
    )
    assert renamed.status_code == 200, renamed.text
    gone = await t.organiser_client.delete(
        f"/api/calendars/{t.calendar['id']}", params={"version": renamed.json()["version"]}
    )
    assert gone.status_code == 204, gone.text
    after = await session.scalar(select(func.count()).select_from(EventOutbox))
    assert after > before, "no outbox event: nothing can tell the space's members live"
