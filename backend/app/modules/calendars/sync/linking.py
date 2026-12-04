"""A remote event that is already an event here (plan M10 task 16, decision 15): one
arriving in the account's copy target whose UID names an event that the account's
person takes part in (organises, or is invited to), sees in full by the lists' rule
and that lies in none of her linked calendars (an event of the system, arriving again
by mail) is linked to that event as a copy (`copies.link_matched`) instead of becoming
a second event of the mirrored calendar. Nowhere else (review R16-7): the same remote
event in two of her linked calendars is an event in each. An event of the mirrored
calendar itself is matched by the import (`importing.write_parsed`, by UID)."""

import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.actor import Actor
from app.modules.calendars.sync.copy_repository import CopyRepository
from app.modules.calendars.sync.provider import RemoteItem
from app.modules.calendars.sync.repository import LinkInfo


async def match(
    session: AsyncSession, actor: Actor, link: LinkInfo, item: RemoteItem
) -> uuid.UUID | None:
    """The event the remote item stands for (known UID), if any."""
    if not link.copy_target or item.draft is None or item.deleted:
        return None
    return await CopyRepository(session, actor.org_id).match(actor, link.id, item.draft.uid)
