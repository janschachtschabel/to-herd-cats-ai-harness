"""A remote event that is already an event here (plan M10 task 16, decision 15): one
arriving in a linked calendar whose UID names an event of another calendar that the
account's person takes part in (organises, or is invited to) and sees in full by the
lists' rule is linked to that event as a copy (`copies.link_matched`) instead of
becoming a second event of the mirrored calendar. An event of the mirrored calendar
itself is matched by the import (`importing.write_parsed`, by UID)."""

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
    if item.draft is None or item.deleted:
        return None
    return await CopyRepository(session, actor.org_id).match(
        actor, link.id, link.calendar_id, item.draft.uid
    )
