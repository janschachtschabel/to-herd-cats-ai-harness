"""The SQL of serving a feed (plan M10 task 8a): pages of the rows a feed's rule passes,
each with whether its person attends it and reads its space by the lists' rule
(`sight.attends_sql`, `sight.reads_sql`), in calendars that are not archived; the
live overrides of a page's series; overrides the rule passes alone (an attendee of
one occurrence only); tombstones of series and single events."""

import uuid
from collections.abc import Sequence
from dataclasses import dataclass

from sqlalchemy import ColumnElement, Result, Select, and_, exists, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.sql.util import ClauseAdapter

from app.modules.calendars.event_models import CalendarEvent
from app.modules.calendars.models import Calendar

# Rows per page of a feed (series with their overrides, lone overrides, tombstones).
FEED_PAGE = 200
# A lone override's series, judged by the feed's rule in a correlated NOT EXISTS (made
# once: an alias is a reference cycle).
_SERIES = CalendarEvent.__table__.alias("feed_series")
_ON_SERIES = ClauseAdapter(_SERIES)


@dataclass(frozen=True, slots=True)
class FeedRule:
    """What a feed holds (`where`, on `CalendarEvent`) and the two facts its sight is
    judged by, as columns."""

    where: ColumnElement[bool]
    attends: ColumnElement[bool]
    reads: ColumnElement[bool]


type Seen = tuple[CalendarEvent, bool, bool]  # (row, attends, reads)


class FeedEventRepository:
    def __init__(self, session: AsyncSession, org_id: uuid.UUID) -> None:
        self.session = session
        self.org_id = org_id

    async def series_page(
        self, rule: FeedRule, after: uuid.UUID | None, *, deleted: bool
    ) -> list[Seen]:
        """A page of series and single events by id: live ones, or tombstones."""
        gone = CalendarEvent.deleted_at.is_not(None) if deleted else _live()
        stmt = self._select(rule).where(rule.where, CalendarEvent.series_id.is_(None), gone)
        return await self._page(stmt, after)

    async def lone_page(self, rule: FeedRule, after: uuid.UUID | None) -> list[Seen]:
        """A page of live overrides the rule passes whose series it does not (a
        correlated NOT EXISTS on the series row, review R8a-4)."""
        series = _SERIES.c
        passes = exists().where(
            series.id == CalendarEvent.series_id,
            series.org_id == self.org_id,
            series.series_id.is_(None),
            series.deleted_at.is_(None),
            _ON_SERIES.traverse(rule.where),
        )
        stmt = self._select(rule).where(
            rule.where, CalendarEvent.series_id.is_not(None), _live(), ~passes
        )
        return await self._page(stmt, after)

    async def overrides_of(self, series_ids: Sequence[uuid.UUID], rule: FeedRule) -> list[Seen]:
        """The live overrides of the series, each judged like its series."""
        if not series_ids:
            return []
        stmt = (
            select(CalendarEvent, rule.attends, rule.reads)
            .where(
                CalendarEvent.org_id == self.org_id,
                CalendarEvent.series_id.in_(series_ids),
                _live(),
            )
            .order_by(CalendarEvent.series_id, CalendarEvent.recurrence_id)
        )
        return _seen(await self.session.execute(stmt))

    async def series_rows(self, series_ids: Sequence[uuid.UUID]) -> dict[uuid.UUID, CalendarEvent]:
        """Lone overrides' series, for the form their occurrences are named in (never
        shown by themselves)."""
        if not series_ids:
            return {}
        stmt = select(CalendarEvent).where(
            CalendarEvent.org_id == self.org_id, CalendarEvent.id.in_(series_ids)
        )
        return {row.id: row for row in (await self.session.scalars(stmt)).all()}

    def _select(self, rule: FeedRule) -> Select[CalendarEvent, bool, bool]:
        return (
            select(CalendarEvent, rule.attends, rule.reads)
            .join(
                Calendar,
                and_(Calendar.id == CalendarEvent.calendar_id, Calendar.org_id == self.org_id),
            )
            .where(CalendarEvent.org_id == self.org_id, Calendar.archived_at.is_(None))
        )

    async def _page(
        self, stmt: Select[CalendarEvent, bool, bool], after: uuid.UUID | None
    ) -> list[Seen]:
        if after is not None:
            stmt = stmt.where(CalendarEvent.id > after)
        stmt = stmt.order_by(CalendarEvent.id).limit(FEED_PAGE)
        return _seen(await self.session.execute(stmt))


def _live() -> ColumnElement[bool]:
    return CalendarEvent.deleted_at.is_(None)


def _seen(result: Result[CalendarEvent, bool, bool]) -> list[Seen]:
    return [(row[0], bool(row[1]), bool(row[2])) for row in result.all()]
