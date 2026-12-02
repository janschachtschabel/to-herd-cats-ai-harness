"""The one way a calendar is archived (re-check RC-M10a-3), for `CalendarService.archive`
and `SubscriptionService.remove` alike: gone for everyone (out of every list, 404 by
id; its rows stay), its feeds ended (`feed_ending.end_feeds_of_calendar`, module review
M10a: they would answer an empty file and count toward their people's ten) and its
subscription deleted with its address (review M10 8b, R8b-3), audited as
`calendar.unsubscribed`. The caller has locked the calendar, then the subscription."""

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.actor import Actor
from app.core.models_base import utcnow
from app.modules.calendars.feed_ending import end_feeds_of_calendar
from app.modules.calendars.models import Calendar
from app.modules.calendars.subscription_audit import audit_subscription
from app.modules.calendars.subscription_models import CalendarSubscription


async def archive_calendar(
    session: AsyncSession,
    actor: Actor,
    calendar: Calendar,
    subscription: CalendarSubscription | None,
) -> None:
    calendar.archived_at = archived_at = utcnow()
    calendar.version += 1
    await end_feeds_of_calendar(session, actor, calendar.id, archived_at)
    if subscription is not None:
        await audit_subscription(session, actor, "calendar.unsubscribed", subscription)
        await session.delete(subscription)
    await session.flush()
