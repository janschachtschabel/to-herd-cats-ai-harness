"""Writing notifications about watched pages, a part of `NotificationRepository`, which
holds the session and the organisation."""

import uuid
from collections.abc import Sequence
from datetime import datetime

from sqlalchemy import and_, delete, func, or_, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.principal import Principal
from app.modules.messaging.notification_models import Notification, NotificationReason


class PageNotifications:
    session: AsyncSession
    org_id: uuid.UUID

    async def drop_about_page(
        self, user_id: uuid.UUID, page_id: uuid.UUID, cause_at: datetime
    ) -> bool:
        """Her own change at `cause_at` takes the entry about the page away; whether there
        was one. One that names a later change stays."""
        gone = await self.session.scalars(
            delete(Notification)
            .where(
                Notification.org_id == self.org_id,
                Notification.user_id == user_id,
                Notification.page_id == page_id,
                Notification.reason == NotificationReason.PAGE_WATCH,
                func.coalesce(Notification.author_at, Notification.created_at) <= cause_at,
            )
            .returning(Notification.id)
        )
        return gone.first() is not None

    async def renew_about_page(
        self,
        user_ids: Sequence[uuid.UUID],
        page_id: uuid.UUID,
        author: Principal,
        cause_at: datetime,
    ) -> list[Notification]:
        """One notification per person about `author`'s change of the page at `cause_at`;
        returned are those newly written. One she has not read stays and names the
        author of the latest change, in whatever order they are handled; one she read
        goes for the new one, unless it is not older than the cause (a redelivery).
        Dated as the change, not as it is handled: a late worker must not make it look
        newer than her own change after it (`drop_about_page`)."""
        if not user_ids:
            return []
        reason = NotificationReason.PAGE_WATCH
        older = and_(
            Notification.org_id == self.org_id,
            Notification.user_id.in_(user_ids),
            Notification.page_id == page_id,
            Notification.reason == reason,
            Notification.created_at < cause_at,
            or_(Notification.author_at.is_(None), Notification.author_at < cause_at),
        )
        await self.session.execute(
            delete(Notification).where(older, Notification.read_at.is_not(None))
        )
        named = {"author_type": author.type, "author_id": author.id, "author_at": cause_at}
        await self.session.execute(update(Notification).where(older).values(named))
        rows = [
            {
                "org_id": self.org_id,
                "user_id": user_id,
                "reason": reason,
                "page_id": page_id,
                "created_at": cause_at,
                **named,
            }
            for user_id in user_ids
        ]
        stmt = (
            insert(Notification)
            .values(rows)
            .on_conflict_do_nothing(
                index_elements=["user_id", "page_id", "reason"],
                index_where=Notification.page_id.is_not(None),
            )
            .returning(Notification)
        )
        return list(await self.session.scalars(stmt))
