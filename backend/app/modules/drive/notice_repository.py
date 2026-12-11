"""SQL of the notification `drive_reconnect` (plan M11 decision 25): one per person and
connection, renewed by each cause (an older one goes, the new one is unread and on top)
unless this transaction wrote it already."""

import uuid
from collections.abc import Sequence

from sqlalchemy import and_, delete, func
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.messaging.notification_models import Notification, NotificationReason


async def tell(
    session: AsyncSession,
    org_id: uuid.UUID,
    account_id: uuid.UUID,
    user_ids: Sequence[uuid.UUID],
) -> list[Notification]:
    """The rows written (none for someone this transaction told already)."""
    if not user_ids:
        return []
    about = and_(
        Notification.org_id == org_id,
        Notification.user_id.in_(user_ids),
        Notification.drive_account_id == account_id,
        Notification.reason == NotificationReason.DRIVE_RECONNECT,
    )
    await session.execute(delete(Notification).where(about, Notification.created_at < func.now()))
    rows = [
        {
            "org_id": org_id,
            "user_id": user_id,
            "reason": NotificationReason.DRIVE_RECONNECT,
            "drive_account_id": account_id,
            "created_at": func.now(),
        }
        for user_id in user_ids
    ]
    stmt = (
        insert(Notification)
        .values(rows)
        .on_conflict_do_nothing(
            index_elements=["user_id", "drive_account_id", "reason"],
            index_where=Notification.drive_account_id.is_not(None),
        )
        .returning(Notification)
    )
    return list(await session.scalars(stmt))
