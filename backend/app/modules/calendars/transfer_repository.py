"""The SQL of importing and exporting iCalendar files (plan M10 task 7b): the live
series a UID names in a calendar (locked, for an import's update), and the export's
pages of series with their overrides and what the exporter attends."""

import uuid
from collections.abc import Sequence

from sqlalchemy import ColumnElement, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.calendars.attendee_models import CalendarEventAttendee
from app.modules.calendars.event_models import CalendarEvent

# Series per page of an export (each with its overrides).
EXPORT_PAGE = 200


class TransferRepository:
    def __init__(self, session: AsyncSession, org_id: uuid.UUID) -> None:
        self.session = session
        self.org_id = org_id

    async def series_by_uid(self, calendar_id: uuid.UUID, uid: str) -> CalendarEvent | None:
        """The calendar's live series (or single event) with the UID, locked like every
        write's lock of an event row (`EventRepository.lock`) and read afresh; a
        tombstone is never found (its UID makes a new row, decision 5, I3)."""
        found: CalendarEvent | None = await self.session.scalar(
            select(CalendarEvent)
            .where(
                CalendarEvent.org_id == self.org_id,
                CalendarEvent.calendar_id == calendar_id,
                CalendarEvent.uid == uid,
                CalendarEvent.recurrence_id.is_(None),
                CalendarEvent.deleted_at.is_(None),
            )
            .with_for_update(key_share=True)
            .execution_options(populate_existing=True)
        )
        return found

    async def series_page(
        self, calendar_id: uuid.UUID, attends: ColumnElement[bool], after: uuid.UUID | None
    ) -> list[tuple[CalendarEvent, bool]]:
        """A page of the calendar's live series and single events by id, each with
        whether the exporter attends it."""
        stmt = (
            select(CalendarEvent, attends)
            .where(
                CalendarEvent.org_id == self.org_id,
                CalendarEvent.calendar_id == calendar_id,
                CalendarEvent.series_id.is_(None),
                CalendarEvent.deleted_at.is_(None),
            )
            .order_by(CalendarEvent.id)
            .limit(EXPORT_PAGE)
        )
        if after is not None:
            stmt = stmt.where(CalendarEvent.id > after)
        return [(row[0], bool(row[1])) for row in (await self.session.execute(stmt)).all()]

    async def overrides_of(
        self, series_ids: Sequence[uuid.UUID], attends: ColumnElement[bool]
    ) -> list[tuple[CalendarEvent, bool]]:
        """The live overrides of the series, by series and recurrence id, each with
        whether the exporter attends it."""
        if not series_ids:
            return []
        stmt = (
            select(CalendarEvent, attends)
            .where(
                CalendarEvent.org_id == self.org_id,
                CalendarEvent.series_id.in_(series_ids),
                CalendarEvent.deleted_at.is_(None),
            )
            .order_by(CalendarEvent.series_id, CalendarEvent.recurrence_id)
        )
        return [(row[0], bool(row[1])) for row in (await self.session.execute(stmt)).all()]

    async def addresses_of(
        self, event_ids: Sequence[uuid.UUID]
    ) -> dict[uuid.UUID, list[CalendarEventAttendee]]:
        """The address attendees of each event row (principals carry no address)."""
        found: dict[uuid.UUID, list[CalendarEventAttendee]] = {i: [] for i in event_ids}
        if not event_ids:
            return found
        stmt = (
            select(CalendarEventAttendee)
            .where(
                CalendarEventAttendee.org_id == self.org_id,
                CalendarEventAttendee.event_id.in_(event_ids),
                CalendarEventAttendee.email.is_not(None),
            )
            .order_by(CalendarEventAttendee.event_id, CalendarEventAttendee.id)
        )
        for attendee in (await self.session.scalars(stmt)).all():
            found[attendee.event_id].append(attendee)
        return found
