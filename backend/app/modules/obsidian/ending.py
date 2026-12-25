"""Connections that end without their person revoking them, audited once as
`obsidian_connection.ended`, ids and counts only: with her deactivation, when she is made
a guest, and all of them when the organisation switches Obsidian off. No key comes back
with the person or the switch."""

import uuid
from datetime import datetime

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.actor import Actor
from app.modules.audit.recorder import record
from app.modules.obsidian.repository import ConnectionRepository

ENDED = "obsidian_connection.ended"


async def end_connections_of_person(
    session: AsyncSession,
    actor: Actor,
    user_id: uuid.UUID,
    now: datetime,
    *,
    reason: str = "user_deactivated",
) -> None:
    ended = await ConnectionRepository(session).revoke_of_user(actor.org_id, user_id, now)
    if ended:
        details = {
            "reason": reason,
            "count": len(ended),
            "connection_ids": [str(id_) for id_ in ended],
        }
        await record(session, actor, ENDED, "user", user_id, details)


async def end_all_connections(session: AsyncSession, actor: Actor, now: datetime) -> None:
    count = await ConnectionRepository(session).revoke_all(actor.org_id, now)
    if count:
        details = {"reason": "switch_off", "count": count}
        await record(session, actor, ENDED, "organization", actor.org_id, details)
