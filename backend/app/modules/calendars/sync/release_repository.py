"""The SQL of emptying a calendar (`calendars/emptying.py`: a linked calendar let go,
review R13c-5, and an archived one, M10c-C-2): a few statements per calendar, whatever
the number of its events."""

import uuid

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.calendars.event_models import CalendarEvent
from app.modules.messaging.notification_models import Notification


class ReleaseRepository:
    def __init__(self, session: AsyncSession, org_id: uuid.UUID) -> None:
        self.session = session
        self.org_id = org_id

    async def noted_people(self, calendar_id: uuid.UUID) -> list[uuid.UUID]:
        """The people holding a notification about a row of the calendar (the deletion
        takes those notifications along: their activity changes), in one query."""
        rows = select(CalendarEvent.id).where(
            CalendarEvent.org_id == self.org_id, CalendarEvent.calendar_id == calendar_id
        )
        stmt = (
            select(Notification.user_id)
            .where(Notification.org_id == self.org_id, Notification.calendar_event_id.in_(rows))
            .distinct()
            .order_by(Notification.user_id)
        )
        return list((await self.session.scalars(stmt)).all())

    async def delete_events(self, calendar_id: uuid.UUID) -> int:
        """Every row of the calendar outright (series, overrides, tombstones) in one
        statement; their attendees, reminders, notifications and event links go by
        their foreign keys (`ON DELETE CASCADE`), a kept conflict loses its event. The
        number of rows deleted."""
        result = await self.session.execute(
            delete(CalendarEvent)
            .where(CalendarEvent.org_id == self.org_id, CalendarEvent.calendar_id == calendar_id)
            .execution_options(synchronize_session=False)
        )
        return int(getattr(result, "rowcount", 0) or 0)
