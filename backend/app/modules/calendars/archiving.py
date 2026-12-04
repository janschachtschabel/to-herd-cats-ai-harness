"""The one way a calendar is archived (re-check RC-M10a-3), for `CalendarService.archive`
and `SubscriptionService.remove` alike: gone for everyone and for good (out of every
list, 404 by id, no way back), so it is emptied at once (review M10c-C-2/C-3,
`emptying.empty_calendar`: every row outright, set-based, its copies withdrawn, the
people who held a notification of a row told their activity changed, one
`calendar.emptied`), its feeds ended (`feed_ending.end_feeds_of_calendar`, module review
M10a: they would answer an empty file and count toward their people's ten) and its
subscription deleted with its address (review M10 8b, R8b-3), audited as
`calendar.unsubscribed`; one `calendar.archived` tells the space's members live
(M10c-C-4).

The caller has locked the calendar, then the subscription. A local calendar is emptied
by its caller before that (`CalendarService.archive`: events and their links before
the calendar, as `sync/releasing.release`), so the emptying here finds nothing left; a
subscription's is emptied here, after the calendar's lock, in the order its fetch takes
(calendar, subscription, events)."""

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.actor import Actor
from app.core.models_base import utcnow
from app.modules.calendars.emptying import empty_calendar
from app.modules.calendars.feed_ending import end_feeds_of_calendar
from app.modules.calendars.live import ARCHIVED, announce
from app.modules.calendars.models import Calendar
from app.modules.calendars.subscription_audit import audit_subscription
from app.modules.calendars.subscription_models import CalendarSubscription


async def archive_calendar(
    session: AsyncSession,
    actor: Actor,
    calendar: Calendar,
    subscription: CalendarSubscription | None,
) -> None:
    await empty_calendar(session, actor, calendar.space_id, calendar.id)
    calendar.archived_at = archived_at = utcnow()
    calendar.version += 1
    await end_feeds_of_calendar(session, actor, calendar.id, archived_at)
    if subscription is not None:
        await audit_subscription(session, actor, "calendar.unsubscribed", subscription)
        await session.delete(subscription)
    await session.flush()
    await announce(session, actor, ARCHIVED, calendar.space_id, calendar.id)
