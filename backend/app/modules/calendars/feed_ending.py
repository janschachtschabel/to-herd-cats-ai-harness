"""Feeds that end without their person revoking them (plan M10 decision 11: a feed
"endet"), each audited once as `calendar_feed.ended`, ids and counts only:

- deactivating a person ends her feeds (`users/service.deactivate`), so reactivating
  her brings none back; the entry names the person, the count and the feeds' ids;
- making a person a guest ends hers the same way (`users/service.update`, reason
  `role_guest`; module review M10a, B-4): a guest has no `calendar.feed`, and her
  role coming back brings no token back;
- switching the organisation's feeds off ends every live feed (`settings.py`), so a
  leaked token never comes back when the switch returns; the entry names the count;
- archiving a calendar ends its feeds (`archiving.archive_calendar`, the one path of
  `service.archive` and `subscriptions.remove`; reason `calendar_archived`; module
  review M10a, re-check RC-M10a-3): they would answer an empty file and count toward
  their people's ten; the entry names the calendar and the count.

Ended feeds stay listed for a month like revoked ones (`core/retention.py`)."""

import uuid
from datetime import datetime

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.actor import Actor
from app.modules.audit.recorder import record
from app.modules.calendars.feed_repository import FeedRepository

ENDED = "calendar_feed.ended"


USER_DEACTIVATED = "user_deactivated"
ROLE_GUEST = "role_guest"


async def end_feeds_of_person(
    session: AsyncSession,
    actor: Actor,
    user_id: uuid.UUID,
    now: datetime,
    *,
    reason: str = USER_DEACTIVATED,
) -> None:
    ended = await FeedRepository(session).revoke_of_user(actor.org_id, user_id, now)
    if ended:
        details = {
            "reason": reason,
            "count": len(ended),
            "feed_ids": sorted(str(feed_id) for feed_id in ended),
        }
        await record(session, actor, ENDED, "user", user_id, details)


async def end_all_feeds(session: AsyncSession, actor: Actor, now: datetime) -> None:
    count = await FeedRepository(session).revoke_all(actor.org_id, now)
    if count:
        details = {"reason": "feeds_disabled", "count": count}
        await record(session, actor, ENDED, "organization", actor.org_id, details)


async def end_feeds_of_calendar(
    session: AsyncSession, actor: Actor, calendar_id: uuid.UUID, now: datetime
) -> None:
    count = len(await FeedRepository(session).revoke_of_calendar(actor.org_id, calendar_id, now))
    if count:
        details = {"reason": "calendar_archived", "count": count}
        await record(session, actor, ENDED, "calendar", calendar_id, details)
