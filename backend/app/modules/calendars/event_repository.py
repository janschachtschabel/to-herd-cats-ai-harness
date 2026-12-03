"""SQL for events. Every statement is scoped by the organisation and leaves out
tombstones and the events of archived calendars; who may see what comes in as SQL
(`sight.py`), so lists filter in the statement."""

import uuid
from collections.abc import Iterable
from datetime import datetime, timedelta

from sqlalchemy import ColumnElement, Select, and_, any_, bindparam, or_, select, update
from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import defer

from app.core.principal import Principal, PrincipalType
from app.modules.calendars.event_models import CalendarEvent
from app.modules.calendars.models import Calendar

UID_INDEX = "uq_calendar_event_uid"
# All-day events float on UTC days: a viewer's day lies up to 14 hours to either side.
ALL_DAY_REACH = timedelta(hours=14)
# Ids as one array parameter: a window may hand over more series than a statement
# takes parameters.
UUID_ARRAY = ARRAY(PG_UUID(as_uuid=True))


class UidTaken(Exception):
    """Another live event of the calendar has the UID (and recurrence id)."""


def reaches(start: datetime, end: datetime) -> ColumnElement[bool]:
    """Events that can reach `[start, end)`: by their start and `recurs_until`, all-day
    ones within `ALL_DAY_REACH` of it (a viewer's day lies up to 14 hours to either
    side of the UTC day they float on)."""
    return or_(
        and_(
            CalendarEvent.all_day.is_(False),
            CalendarEvent.starts_at < end,
            or_(CalendarEvent.recurs_until.is_(None), CalendarEvent.recurs_until >= start),
        ),
        and_(
            CalendarEvent.all_day.is_(True),
            CalendarEvent.starts_at < end + ALL_DAY_REACH,
            or_(
                CalendarEvent.recurs_until.is_(None),
                CalendarEvent.recurs_until >= start - ALL_DAY_REACH,
            ),
        ),
    )


def _live() -> ColumnElement[bool]:
    return and_(CalendarEvent.deleted_at.is_(None), Calendar.archived_at.is_(None))


class EventRepository:
    def __init__(self, session: AsyncSession, org_id: uuid.UUID) -> None:
        self.session = session
        self.org_id = org_id

    def _select(self) -> Select[CalendarEvent]:
        return (
            select(CalendarEvent)
            .join(Calendar, Calendar.id == CalendarEvent.calendar_id)
            .where(CalendarEvent.org_id == self.org_id, _live())
        )

    async def find(
        self, event_id: uuid.UUID, seen: ColumnElement[bool], attends: ColumnElement[bool]
    ) -> tuple[CalendarEvent, bool] | None:
        """The event if it passes `seen`, with whether the caller attends it, in one
        statement: one the caller may not see costs what an unknown id costs."""
        stmt = (
            select(CalendarEvent, attends)
            .join(Calendar, Calendar.id == CalendarEvent.calendar_id)
            .where(CalendarEvent.org_id == self.org_id, _live(), CalendarEvent.id == event_id, seen)
        )
        row = (await self.session.execute(stmt)).first()
        return None if row is None else (row[0], bool(row[1]))

    async def attended(
        self, events: Iterable[CalendarEvent], attends: ColumnElement[bool]
    ) -> set[uuid.UUID]:
        """Which of `events` (tombstones too) the caller attends, in one statement."""
        ids = [event.id for event in events]
        if not ids:
            return set()
        stmt = select(CalendarEvent.id).where(
            CalendarEvent.org_id == self.org_id,
            CalendarEvent.id == any_(bindparam("attended_ids", ids, type_=UUID_ARRAY)),
            attends,
        )
        return set((await self.session.scalars(stmt)).all())

    async def lock(self, event_id: uuid.UUID) -> CalendarEvent | None:
        """The live event, locked until the transaction ends and read afresh (a write
        checks the version it read under this lock). A series is locked before its
        overrides, everywhere. Writes never change a row's key, so every lock of an event
        row is `FOR NO KEY UPDATE`: writes still exclude each other, and a
        reminder's firing (whose notification takes the row `FOR KEY SHARE`) never waits
        for one (review M10 task 6, R6-2)."""
        found: CalendarEvent | None = await self.session.scalar(
            self._select()
            .where(CalendarEvent.id == event_id)
            .with_for_update(key_share=True, of=CalendarEvent)
            .execution_options(populate_existing=True)
        )
        return found

    async def overrides_of(
        self, series_id: uuid.UUID, *, since: datetime | None = None
    ) -> list[CalendarEvent]:
        """The series' live overrides (those for occurrences from the wall time `since`
        on, if given), locked, by recurrence id."""
        stmt = (
            select(CalendarEvent)
            .where(
                CalendarEvent.org_id == self.org_id,
                CalendarEvent.deleted_at.is_(None),
                CalendarEvent.series_id == series_id,
            )
            .order_by(CalendarEvent.recurrence_id)
            .with_for_update(key_share=True)
            .execution_options(populate_existing=True)
        )
        if since is not None:
            stmt = stmt.where(CalendarEvent.recurrence_id >= since)
        return list((await self.session.scalars(stmt)).all())

    async def override_at(self, series_id: uuid.UUID, wall: datetime) -> CalendarEvent | None:
        """The series' live override of its occurrence `wall`, locked."""
        found: CalendarEvent | None = await self.session.scalar(
            select(CalendarEvent)
            .where(
                CalendarEvent.org_id == self.org_id,
                CalendarEvent.deleted_at.is_(None),
                CalendarEvent.series_id == series_id,
                CalendarEvent.recurrence_id == wall,
            )
            .with_for_update(key_share=True)
            .execution_options(populate_existing=True)
        )
        return found

    async def organiser(self, event_id: uuid.UUID) -> Principal | None:
        """Who organises the event (a tombstone too); None for no such event."""
        stmt = select(CalendarEvent.organizer_type, CalendarEvent.organizer_id).where(
            CalendarEvent.org_id == self.org_id, CalendarEvent.id == event_id
        )
        row = (await self.session.execute(stmt)).first()
        return None if row is None else Principal(PrincipalType(row[0]), row[1])

    async def calendar_zone(self, calendar_id: uuid.UUID) -> str:
        """The zone of the event's calendar, for times sent without one."""
        stmt = select(Calendar.time_zone).where(
            Calendar.org_id == self.org_id, Calendar.id == calendar_id
        )
        zone: str = (await self.session.execute(stmt)).scalar_one()
        return zone

    async def add(self, event: CalendarEvent) -> CalendarEvent:
        """Stores the event; `UidTaken` when the calendar has a live event with its UID
        (and recurrence id). The rest of the transaction stays (a savepoint)."""
        try:
            async with self.session.begin_nested():
                self.session.add(event)
                await self.session.flush()
        except IntegrityError as exc:
            if UID_INDEX in str(exc.orig):
                raise UidTaken from None
            raise
        return event

    async def mark_copy_out(self, ids: Iterable[uuid.UUID], run: bool | None) -> None:
        """What a write does to `copy_out` (I18) on the rows it wrote (`ids`): a person's
        write (`run` None) frees them; a run's only ever lowers it: one whose reads may not
        go outside (`run` False) holds back the series and every override and part of it
        (the content reached them), one that may leaves them as they are."""
        rows = {row for row in ids if row is not None}
        if run is None:
            await self.set_copy_out(rows, True)
        elif not run:
            await self.lower_copy_out(rows)

    async def lower_copy_out(self, ids: Iterable[uuid.UUID]) -> None:
        """`copy_out` false on the rows and every override of them (a run's write, I18)."""
        rows = sorted(set(ids))
        stmt = (
            update(CalendarEvent)
            .where(
                CalendarEvent.org_id == self.org_id,
                or_(CalendarEvent.id.in_(rows), CalendarEvent.series_id.in_(rows)),
                CalendarEvent.copy_out.is_(True),
            )
            .values(copy_out=False)
            .execution_options(synchronize_session="fetch")
        )
        await self.session.execute(stmt)

    async def set_copy_out(self, ids: Iterable[uuid.UUID], value: bool) -> None:
        """Whether mirror copies may take the rows out (I18), on the rows that differ;
        the rows of the session follow."""
        stmt = (
            update(CalendarEvent)
            .where(
                CalendarEvent.org_id == self.org_id,
                CalendarEvent.id.in_(sorted(set(ids))),
                CalendarEvent.copy_out.is_not(value),
            )
            .values(copy_out=value)
            .execution_options(synchronize_session="fetch")
        )
        await self.session.execute(stmt)

    async def in_window(
        self,
        rule: ColumnElement[bool],
        reads: ColumnElement[bool],
        start: datetime,
        end: datetime,
        *,
        calendar_ids: list[uuid.UUID] | None,
        title: str | None,
        full: ColumnElement[bool],
        attends: ColumnElement[bool],
        limit: int,
    ) -> list[tuple[CalendarEvent, bool, bool]]:
        """The events passing `rule` that can reach `[start, end)` (all-day ones
        within `ALL_DAY_REACH` of it), each with whether the caller reads its space
        and whether it attends the event; at most `limit`. With `title`, only those
        whose title holds it among those the caller sees in full (`full`): a search
        never answers by hidden content. The
        rows come without `description` (up to 20,000 characters, never in a list);
        reading it raises."""
        stmt = (
            select(CalendarEvent, reads, attends)
            .options(defer(CalendarEvent.description, raiseload=True))
            .join(Calendar, Calendar.id == CalendarEvent.calendar_id)
            .where(
                CalendarEvent.org_id == self.org_id,
                _live(),
                rule,
                reaches(start, end),
            )
            .order_by(CalendarEvent.starts_at, CalendarEvent.id)
            .limit(limit)
        )
        if calendar_ids is not None:
            stmt = stmt.where(CalendarEvent.calendar_id.in_(calendar_ids))
        if title is not None:
            stmt = stmt.where(full, CalendarEvent.title.icontains(title, autoescape=True))
        return [(row[0], bool(row[1]), bool(row[2])) for row in await self.session.execute(stmt)]

    async def overridden(self, series_ids: list[uuid.UUID]) -> set[tuple[uuid.UUID, datetime]]:
        """(series, recurrence id) of every live override of the series, wherever it
        moved to: the occurrence it takes the place of is not listed."""
        if not series_ids:
            return set()
        stmt = select(CalendarEvent.series_id, CalendarEvent.recurrence_id).where(
            CalendarEvent.org_id == self.org_id,
            CalendarEvent.deleted_at.is_(None),
            CalendarEvent.series_id == any_(bindparam("series_ids", series_ids, type_=UUID_ARRAY)),
        )
        return {
            (row[0], row[1])
            for row in await self.session.execute(stmt)
            if row[0] is not None and row[1] is not None
        }
