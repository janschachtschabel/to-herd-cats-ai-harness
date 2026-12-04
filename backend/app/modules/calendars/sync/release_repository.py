"""The SQL of emptying a calendar (`calendars/emptying.py`: a linked calendar let go,
review R13c-5, and an archived one, M10c-C-2): a few statements per calendar, whatever
the number of its events; `among` narrows them to some of its rows (the upkeep's
batches, re-check RC-M10c-C-1). `left_in_archived` finds those rows, across
organisations (the worker's upkeep acts for the installation)."""

import uuid
from collections.abc import Sequence
from typing import NamedTuple

from sqlalchemy import ColumnElement, delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.calendars.event_models import CalendarEvent
from app.modules.calendars.models import Calendar
from app.modules.messaging.notification_models import Notification


class Left(NamedTuple):
    """A row left in an archived calendar."""

    org_id: uuid.UUID
    space_id: uuid.UUID
    calendar_id: uuid.UUID
    id: uuid.UUID


async def left_in_archived(session: AsyncSession, limit: int) -> list[Left]:
    """Up to `limit` event rows of archived calendars, by id (no lock: the emptying
    takes the copies' event links before it deletes the rows, re-check RC16-2)."""
    stmt = (
        select(
            CalendarEvent.org_id,
            CalendarEvent.space_id,
            CalendarEvent.calendar_id,
            CalendarEvent.id,
        )
        .join(Calendar, Calendar.id == CalendarEvent.calendar_id)
        .where(Calendar.archived_at.is_not(None))
        .order_by(CalendarEvent.id)
        .limit(limit)
    )
    return [Left(*row) for row in (await session.execute(stmt)).all()]


def rows_of(calendar_id: uuid.UUID, among: Sequence[uuid.UUID] | None) -> ColumnElement[bool]:
    """The calendar's rows, or only those of `among`."""
    rows = CalendarEvent.calendar_id == calendar_id
    return rows if among is None else rows & CalendarEvent.id.in_(among)


class ReleaseRepository:
    def __init__(self, session: AsyncSession, org_id: uuid.UUID) -> None:
        self.session = session
        self.org_id = org_id

    async def noted_people(self, rows: ColumnElement[bool]) -> list[uuid.UUID]:
        """The people holding a notification about one of the rows (the deletion takes
        those notifications along: their activity changes), in one query."""
        ids = select(CalendarEvent.id).where(CalendarEvent.org_id == self.org_id, rows)
        stmt = (
            select(Notification.user_id)
            .where(Notification.org_id == self.org_id, Notification.calendar_event_id.in_(ids))
            .distinct()
            .order_by(Notification.user_id)
        )
        return list((await self.session.scalars(stmt)).all())

    async def delete_events(self, rows: ColumnElement[bool]) -> int:
        """The rows outright (series, overrides, tombstones) in one statement; their
        attendees, reminders, notifications and event links go by their foreign keys
        (`ON DELETE CASCADE`), a kept conflict loses its event. The number of rows
        deleted."""
        result = await self.session.execute(
            delete(CalendarEvent)
            .where(CalendarEvent.org_id == self.org_id, rows)
            .execution_options(synchronize_session=False)
        )
        return int(getattr(result, "rowcount", 0) or 0)
