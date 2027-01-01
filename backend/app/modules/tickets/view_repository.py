"""The SQL of the ticket views (plan M4 task 5): board, epic overview, counts, and the
due dates the calendar overlays (plan M10 task 9). Scoped
like `TicketRepository` (the actor's organisation, the spaces where it may read
tickets), with the list's filters; each view is a fixed number of statements, however
many tickets and statuses there are (no query per column or per epic).

Board order (decision 8): priority descending, due date ascending (none last),
number ascending; a position in it is (`-rank`, due date, number), compared as one. A
space's board and its daily view put the places people gave by hand first (`PLACED_KEY`,
spec 2027-01-01-ticket-neben-dem-board): cards without one stand on top in the fixed
order, the placed ones below by their place. My board knows the fixed order alone.
"""

import dataclasses
import uuid
from collections import defaultdict
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date

from sqlalchemy import ColumnElement, Double, and_, func, literal, select, tuple_
from sqlalchemy.orm import defer, load_only

from app.core.principal import PrincipalType
from app.core.repository import DayKey, from_day
from app.modules.tickets.listing import LAST_DAY, Filters
from app.modules.tickets.models import (
    Priority,
    StatusCategory,
    TicketKind,
    TicketStatus,
    WorkItem,
)
from app.modules.tickets.place_models import TicketPlace
from app.modules.tickets.repository import PRIORITY_RANK, TicketRepository, TicketView

OPEN_CATEGORIES = (StatusCategory.OPEN, StatusCategory.ACTIVE, StatusCategory.REVIEW)
_DUE = func.coalesce(WorkItem.due_on, LAST_DAY)
BOARD_KEY = (-PRIORITY_RANK, _DUE, WorkItem.number)
# The card's place in its column; 0 without one (or with one of an earlier stay there).
PLACE: ColumnElement[float] = func.coalesce(
    select(TicketPlace.rank)
    .where(TicketPlace.ticket_id == WorkItem.id, TicketPlace.since == WorkItem.status_changed_at)
    .correlate(WorkItem)
    .scalar_subquery(),
    0.0,
)
PLACED_KEY = (PLACE, *BOARD_KEY)


@dataclass(frozen=True, slots=True)
class BoardPosition:
    """Where a column's page ended: its last ticket's place in the board order."""

    rank: int  # minus the priority's rank
    due: date
    number: int
    place: float = 0.0


def board_position(view: TicketView) -> BoardPosition:
    ticket = view.ticket
    rank, due = -Priority(ticket.priority).rank, ticket.due_on or LAST_DAY
    return BoardPosition(rank, due, ticket.number, view.place)


class ViewRepository(TicketRepository):
    def _in_space(self, space_id: uuid.UUID) -> ColumnElement[bool]:
        return WorkItem.space_id == space_id

    def _placed(self, row: Sequence[object]) -> TicketView:
        """A row of `_views()` with `PLACE` at its end."""
        *view, place = row
        return dataclasses.replace(self._view(view), place=float(str(place)))

    async def column_counts(self, space_id: uuid.UUID, filters: Filters) -> dict[uuid.UUID, int]:
        """How many tickets each status of the space holds, under the filters."""
        stmt = (
            select(WorkItem.status_id, func.count())
            .where(self._visible(), self._in_space(space_id))
            .group_by(WorkItem.status_id)
        )
        stmt = self._filtered(stmt, filters)
        return {status_id: int(n) for status_id, n in await self.session.execute(stmt)}

    async def first_pages(
        self, space_id: uuid.UUID, filters: Filters, limit: int
    ) -> dict[uuid.UUID, list[TicketView]]:
        """Up to `limit` tickets of every status of the space, in board order, in one
        statement (a rank within each status)."""
        rank = func.row_number().over(partition_by=WorkItem.status_id, order_by=PLACED_KEY)
        ranked = select(WorkItem.id, rank.label("rank")).where(
            self._visible(), self._in_space(space_id)
        )
        inner = self._filtered(ranked, filters).subquery()
        top = select(inner.c.id).where(inner.c.rank <= limit)
        stmt = (
            self._views()
            .add_columns(PLACE)
            .where(WorkItem.id.in_(top))
            .order_by(*PLACED_KEY)
            .options(defer(WorkItem.description_md))  # a card shows no description
        )
        columns: dict[uuid.UUID, list[TicketView]] = defaultdict(list)
        for row in await self.session.execute(stmt):
            view = self._placed(row)
            columns[view.ticket.status_id].append(view)
        return columns

    async def column(
        self,
        space_id: uuid.UUID,
        status_id: uuid.UUID,
        filters: Filters,
        after: BoardPosition | None,
        limit: int,
    ) -> list[TicketView]:
        """A page of one status's tickets, in board order, after `after`."""
        stmt = self._views().add_columns(PLACE)
        stmt = stmt.where(self._in_space(space_id), WorkItem.status_id == status_id)
        stmt = self._filtered(stmt, filters)
        if after is not None:
            stmt = stmt.where(
                tuple_(*PLACED_KEY)
                > tuple_(
                    literal(after.place, Double),
                    literal(after.rank),
                    literal(after.due),
                    literal(after.number),
                )
            )
        rows = await self.session.execute(stmt.order_by(*PLACED_KEY).limit(limit))
        return [self._placed(row) for row in rows]

    async def ordered(
        self, space_id: uuid.UUID, status_id: uuid.UUID | None = None
    ) -> set[uuid.UUID]:
        """The statuses of the space (or that one) whose column somebody ordered by hand."""
        stmt = (
            select(WorkItem.status_id)
            .join(
                TicketPlace,
                and_(
                    TicketPlace.ticket_id == WorkItem.id,
                    TicketPlace.since == WorkItem.status_changed_at,
                ),
            )
            .where(self._visible(), self._in_space(space_id))
            .distinct()
        )
        if status_id is not None:
            stmt = stmt.where(WorkItem.status_id == status_id)
        return set(await self.session.scalars(stmt))

    async def epics(
        self, space_id: uuid.UUID, before_number: int | None, limit: int
    ) -> list[TicketView]:
        """The space's epics, newest first."""
        stmt = self._views().where(self._in_space(space_id), WorkItem.kind == TicketKind.EPIC)
        if before_number is not None:
            stmt = stmt.where(WorkItem.number < before_number)
        rows = await self.session.execute(stmt.order_by(WorkItem.number.desc()).limit(limit))
        return [self._view(row) for row in rows]

    async def children_of(
        self, ticket_ids: list[uuid.UUID]
    ) -> dict[uuid.UUID, dict[StatusCategory, int]]:
        """How many children each ticket has, per category, in one statement (tickets
        the actor has read: their children live in their space)."""
        found: dict[uuid.UUID, dict[StatusCategory, int]] = defaultdict(dict)
        if not ticket_ids:
            return found
        stmt = (
            select(WorkItem.parent_id, TicketStatus.category, func.count())
            .join(TicketStatus, TicketStatus.id == WorkItem.status_id)
            .where(WorkItem.org_id == self.scope.org_id, WorkItem.parent_id.in_(ticket_ids))
            .group_by(WorkItem.parent_id, TicketStatus.category)
        )
        for parent_id, category, n in await self.session.execute(stmt):
            if parent_id is not None:
                found[parent_id][StatusCategory(category)] = int(n)
        return found

    async def assigned_open(self, user_id: uuid.UUID) -> int:
        """The person's tickets not done or cancelled, in the spaces the actor sees."""
        stmt = (
            select(func.count())
            .select_from(WorkItem)
            .join(TicketStatus, TicketStatus.id == WorkItem.status_id)
            .where(
                self._visible(),
                WorkItem.assignee_type == PrincipalType.USER,
                WorkItem.assignee_id == user_id,
                TicketStatus.category.in_(OPEN_CATEGORIES),
            )
        )
        return int(await self.session.scalar(stmt) or 0)

    async def due_between(
        self, start: date, end: date, key: DayKey | None, limit: int
    ) -> list[WorkItem]:
        """The tickets not done or cancelled that are due on a day in `[start, end)`,
        by (due day, id) from `key` on (the calendar's overlays): what showing one
        needs, nothing more."""
        stmt = (
            select(WorkItem)
            .join(TicketStatus, TicketStatus.id == WorkItem.status_id)
            .where(
                self._visible(),
                WorkItem.due_on >= start,
                WorkItem.due_on < end,
                TicketStatus.category.in_(OPEN_CATEGORIES),
                from_day(WorkItem.due_on, WorkItem.id, key),  # type: ignore[arg-type]
            )
            .options(load_only(WorkItem.space_id, WorkItem.number, WorkItem.title, WorkItem.due_on))
            .order_by(WorkItem.due_on, WorkItem.id)
            .limit(limit)
        )
        return list((await self.session.scalars(stmt)).all())
