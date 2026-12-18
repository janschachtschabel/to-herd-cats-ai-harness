"""Writing notifications about calendar events (invitations, answers, reminders), a
part of `NotificationRepository`, which holds the session and the organisation."""

import uuid
from datetime import datetime

from sqlalchemy import ColumnElement, and_, delete, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.models_base import utcnow
from app.modules.messaging.notification_models import Notification, NotificationReason

# The unique key of notifications about calendar events (with NULLS NOT DISTINCT: one
# per person, event and reason; a reminder one per occurrence).
EVENT_KEY = ["user_id", "calendar_event_id", "reason", "occurs_at"]


class EventNotifications:
    session: AsyncSession
    org_id: uuid.UUID

    async def renew_about_event(
        self,
        user_id: uuid.UUID,
        event_id: uuid.UUID,
        reason: NotificationReason,
        cause_at: datetime,
    ) -> Notification | None:
        """The one notification about a calendar event for `user_id` and `reason`,
        renewed for a cause written at `cause_at` (unread, on top: an earlier one goes)
        unless the stored one is not older than the cause (a redelivered cause leaves it
        as it is, read or not: review M10 task 4, R4-2); None if nothing new was written
        (that, or a concurrent delivery wrote it first). A new one is dated no earlier
        than its cause, so a node whose clock is behind still sees it as current."""
        await self.session.execute(
            delete(Notification).where(
                Notification.org_id == self.org_id,
                Notification.user_id == user_id,
                Notification.calendar_event_id == event_id,
                Notification.reason == reason,
                Notification.occurs_at.is_(None),
                Notification.created_at < cause_at,
            )
        )
        row = {
            "org_id": self.org_id,
            "user_id": user_id,
            "reason": reason,
            "calendar_event_id": event_id,
            "created_at": max(utcnow(), cause_at),
        }
        stmt = (
            insert(Notification)
            .values([row])
            .on_conflict_do_nothing(
                index_elements=EVENT_KEY, index_where=Notification.calendar_event_id.is_not(None)
            )
            .returning(Notification)
        )
        renewed: Notification | None = await self.session.scalar(stmt)
        return renewed

    async def add_reminder(
        self, user_id: uuid.UUID, event_id: uuid.UUID, occurs_at: datetime
    ) -> Notification | None:
        """The person's reminder of the event's occurrence starting at `occurs_at`: one
        per occurrence, renewed by each further reminder of it (the old row goes, a new
        one comes: unread, on top; review M10 task 6, R6-1). None: a concurrent firing
        of another of her reminders of it wrote it first."""
        await self.session.execute(
            delete(Notification).where(self._reminder_of(user_id, event_id, occurs_at))
        )
        row = {
            "org_id": self.org_id,
            "user_id": user_id,
            "reason": NotificationReason.EVENT_REMINDER,
            "calendar_event_id": event_id,
            "occurs_at": occurs_at,
        }
        stmt = (
            insert(Notification)
            .values([row])
            .on_conflict_do_nothing(
                index_elements=EVENT_KEY, index_where=Notification.calendar_event_id.is_not(None)
            )
            .returning(Notification)
        )
        added: Notification | None = await self.session.scalar(stmt)
        return added

    def _reminder_of(
        self, user_id: uuid.UUID, event_id: uuid.UUID, occurs_at: datetime
    ) -> ColumnElement[bool]:
        return and_(
            Notification.org_id == self.org_id,
            Notification.user_id == user_id,
            Notification.calendar_event_id == event_id,
            Notification.reason == NotificationReason.EVENT_REMINDER,
            Notification.occurs_at == occurs_at,
        )

    async def withdraw_reminder(
        self, user_id: uuid.UUID, event_id: uuid.UUID, occurs_at: datetime
    ) -> bool:
        """The person's reminder of the event row's occurrence starting at `occurs_at`
        goes (it moved: re-check M10 task 6, RC6-2); whether there was one."""
        stmt = delete(Notification).where(self._reminder_of(user_id, event_id, occurs_at))
        result = await self.session.execute(stmt.returning(Notification.id))
        return bool(result.all())

    async def hand_over_reminder(
        self, user_id: uuid.UUID, source_id: uuid.UUID, target_id: uuid.UUID, occurs_at: datetime
    ) -> bool:
        """The person's reminder of `source`'s occurrence starting at `occurs_at` names
        `target`, which took that occurrence over (a new row, so it has none of its
        own); whether there was one."""
        stmt = (
            update(Notification)
            .where(self._reminder_of(user_id, source_id, occurs_at))
            .values(calendar_event_id=target_id)
            .execution_options(synchronize_session="fetch")
        )
        result = await self.session.execute(stmt.returning(Notification.id))
        return bool(result.all())
