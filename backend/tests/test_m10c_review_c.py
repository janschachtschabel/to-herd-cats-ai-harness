"""Whole-M10 review, area C: proofs (each fails at 7f7bb27)."""

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.calendars.event_models import CalendarEvent
from tests.factories_ical import ics, vevent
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
