"""SQL of the notification `mail_paused` (plan M11 decision 25, task 15a): one per
person and mailbox, renewed by each cause (an older one goes, the new one is unread
and on top) unless this transaction wrote it already."""

import uuid
from collections.abc import Sequence

from sqlalchemy import and_, delete, func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.mail.models import Mailbox
from app.modules.messaging.notification_models import Notification, NotificationReason


async def tell(
    session: AsyncSession,
    org_id: uuid.UUID,
    mailbox_id: uuid.UUID,
    user_ids: Sequence[uuid.UUID],
) -> list[Notification]:
    """The rows written (none for someone this transaction told already)."""
    if not user_ids:
        return []
    about = and_(
        Notification.org_id == org_id,
        Notification.user_id.in_(user_ids),
        Notification.mailbox_id == mailbox_id,
        Notification.reason == NotificationReason.MAIL_PAUSED,
    )
    await session.execute(delete(Notification).where(about, Notification.created_at < func.now()))
    rows = [
        {
            "org_id": org_id,
            "user_id": user_id,
            "reason": NotificationReason.MAIL_PAUSED,
            "mailbox_id": mailbox_id,
            "created_at": func.now(),
        }
        for user_id in user_ids
    ]
    stmt = (
        insert(Notification)
        .values(rows)
        .on_conflict_do_nothing(
            index_elements=["user_id", "mailbox_id", "reason"],
            index_where=Notification.mailbox_id.is_not(None),
        )
        .returning(Notification)
    )
    return list(await session.scalars(stmt))


async def mailboxes(
    session: AsyncSession, org_id: uuid.UUID, ids: Sequence[uuid.UUID]
) -> list[Mailbox]:
    """The rows of `ids` (already locked by the caller), in id order."""
    if not ids:
        return []
    stmt = (
        select(Mailbox)
        .where(Mailbox.org_id == org_id, Mailbox.id.in_(ids))
        .order_by(Mailbox.id)
        .execution_options(populate_existing=True)
    )
    return list(await session.scalars(stmt))
