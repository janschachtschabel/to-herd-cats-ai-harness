"""Telling the person of a linked calendar's account (plan M10 decision 7, task 13c):
one `calendar_sync` notification about the account, renewed by each cause, in the
caller's transaction: the account turned `failing` (five failures in a row) or
`needs_reconnect` (the access was refused, or its app moved: `standing.access_lost`),
a conflict was kept, or a link turned too large. It carries the account's id alone;
the activity shows what the account's state is now (`messaging/activity_sync.py`).
Announced live as the system (`notification.created`, ids only)."""

import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.outbox import EventActor
from app.core.principal import Principal
from app.modules.calendars.sync.repository import SyncRepository
from app.modules.messaging.notifications import announce_as


async def tell(
    session: AsyncSession, org_id: uuid.UUID, user_id: uuid.UUID, account_id: uuid.UUID
) -> None:
    told = await SyncRepository(session, org_id).tell(user_id, account_id)
    if told is not None:
        await announce_as(session, EventActor(org_id, Principal.system()), None, told)
