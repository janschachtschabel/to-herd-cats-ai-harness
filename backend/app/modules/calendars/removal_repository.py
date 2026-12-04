"""The SQL of deleting series outright (`removal.py`)."""

import uuid
from collections.abc import Sequence

from sqlalchemy import delete, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.calendars.event_models import CalendarEvent
from app.modules.messaging.notification_models import Notification


class RemovalRepository:
    def __init__(self, session: AsyncSession, org_id: uuid.UUID) -> None:
        self.session = session
        self.org_id = org_id

    async def noted_people(self, series_ids: Sequence[uuid.UUID]) -> list[uuid.UUID]:
        """The people holding a notification about one of the series or its overrides
        (the deletion takes those notifications along: their activity changes)."""
        rows = select(CalendarEvent.id).where(
            CalendarEvent.org_id == self.org_id,
            or_(CalendarEvent.id.in_(series_ids), CalendarEvent.series_id.in_(series_ids)),
        )
        stmt = (
            select(Notification.user_id)
            .where(Notification.org_id == self.org_id, Notification.calendar_event_id.in_(rows))
            .distinct()
            .order_by(Notification.user_id)
        )
        return list((await self.session.scalars(stmt)).all())

    async def delete_events(self, series_ids: Sequence[uuid.UUID]) -> None:
        """Deletes the rows outright; their overrides, attendees, reminders and
        notifications go by their foreign keys (`ON DELETE CASCADE`)."""
        await self.session.execute(
            delete(CalendarEvent).where(
                CalendarEvent.org_id == self.org_id, CalendarEvent.id.in_(series_ids)
            )
        )
