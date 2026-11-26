"""Feeds that end without their person revoking them (plan M10 decision 11: a feed
"endet"), each audited once as `calendar_feed.ended`, ids and counts only:

- deactivating a person ends her feeds (`users/service.deactivate`), so reactivating
  her brings none back; the entry names the person, the count and the feeds' ids;
- switching the organisation's feeds off ends every live feed (`settings.py`), so a
  leaked token never comes back when the switch returns; the entry names the count.

Ended feeds stay listed for a month like revoked ones (`core/retention.py`)."""

import uuid
from datetime import datetime

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.actor import Actor
from app.modules.audit.recorder import record
from app.modules.calendars.feed_repository import FeedRepository

ENDED = "calendar_feed.ended"


async def end_feeds_of_person(
    session: AsyncSession, actor: Actor, user_id: uuid.UUID, now: datetime
) -> None:
    ended = await FeedRepository(session).revoke_of_user(actor.org_id, user_id, now)
    if ended:
        details = {
            "reason": "user_deactivated",
            "count": len(ended),
            "feed_ids": sorted(str(feed_id) for feed_id in ended),
        }
        await record(session, actor, ENDED, "user", user_id, details)


async def end_all_feeds(session: AsyncSession, actor: Actor, now: datetime) -> None:
    count = await FeedRepository(session).revoke_all(actor.org_id, now)
    if count:
        details = {"reason": "feeds_disabled", "count": count}
        await record(session, actor, ENDED, "organization", actor.org_id, details)
