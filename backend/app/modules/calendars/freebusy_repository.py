"""SQL for free/busy (plan M10 task 5, decision 4). Scoped by the organisation; who may
ask is judged before (`freebusy.py`). It reads whose busy times an event makes, never
who may see the event: busy times are not content."""

import uuid
from collections.abc import Collection, Sequence
from datetime import datetime
from typing import NamedTuple

from sqlalchemy import (
    BindParameter,
    ColumnElement,
    all_,
    and_,
    any_,
    bindparam,
    func,
    or_,
    select,
)
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import defer

from app.core.principal import PrincipalType
from app.modules.agents.models import Agent, AgentStatus
from app.modules.calendars.attendee_models import CalendarEventAttendee, Response
from app.modules.calendars.event_models import CalendarEvent, EventStatus
from app.modules.calendars.event_repository import UUID_ARRAY, reaches
from app.modules.calendars.models import Calendar, CalendarKind
from app.modules.spaces.models import Space, SpaceKind
from app.modules.users.models import User

Attendee = CalendarEventAttendee

# The kinds whose events make the owner of the personal space busy (decision 4: its own
# and linked ones; a subscription's are the system's, review M10a-A-1).
PERSONAL_BUSY_KINDS = (CalendarKind.LOCAL, CalendarKind.EXTERNAL)


class BusyRow(NamedTuple):
    """A row that can make someone busy: those of the people asked about invited to it
    and not declined, and whether it makes the owner of its personal space busy."""

    event: CalendarEvent
    invited: list[uuid.UUID]
    owners_busy: bool


class NamedRow(NamedTuple):
    """A row of the event a question names (`except_event`): an override names its
    series and the occurrence it stands for; `series`, whether it is a series."""

    id: uuid.UUID
    series_id: uuid.UUID | None
    recurrence_id: datetime | None
    series: bool


class FreeBusyRepository:
    def __init__(self, session: AsyncSession, org_id: uuid.UUID) -> None:
        self.session = session
        self.org_id = org_id

    async def zones_of(self, ids: Collection[uuid.UUID]) -> dict[uuid.UUID, str | None]:
        """The active people among `ids`, each with her own time zone (or none)."""
        if not ids:
            return {}
        stmt = select(User.id, User.time_zone).where(
            User.org_id == self.org_id, User.id.in_(ids), User.is_active.is_(True)
        )
        return {row[0]: row[1] for row in await self.session.execute(stmt)}

    async def agents(self, ids: Collection[uuid.UUID], *, viewer: uuid.UUID) -> set[uuid.UUID]:
        """The agents among `ids` the directory shows `viewer` (one with `ai.use`): not
        drafts, a personal agent only to its owner."""
        if not ids:
            return set()
        stmt = select(Agent.id).where(
            Agent.org_id == self.org_id,
            Agent.id.in_(ids),
            Agent.status != AgentStatus.DRAFT,
            or_(Agent.owner_user_id.is_(None), Agent.owner_user_id == viewer),
        )
        return set((await self.session.scalars(stmt)).all())

    async def personal_spaces(self, people: Collection[uuid.UUID]) -> dict[uuid.UUID, uuid.UUID]:
        """The personal space of each of `people`: space id → person."""
        if not people:
            return {}
        stmt = select(Space.id, Space.owner_user_id).where(
            Space.org_id == self.org_id,
            Space.kind == SpaceKind.PERSONAL,
            Space.owner_user_id.in_(people),
        )
        return {row[0]: row[1] for row in await self.session.execute(stmt) if row[1] is not None}

    async def busy_rows(
        self,
        people: Collection[uuid.UUID],
        spaces: Collection[uuid.UUID],
        start: datetime,
        end: datetime,
        *,
        limit: int,
        left_out: Collection[uuid.UUID] = (),
    ) -> list[BusyRow]:
        """Live, busy, not cancelled event rows that can reach `[start, end)` (all-day
        ones within `ALL_DAY_REACH`) and make one of `people` busy: in a calendar of
        `PERSONAL_BUSY_KINDS` in one of their personal `spaces`, organised by one of
        them, or one of them invited and not declined. Each row comes with those of
        `people` invited to it and not declined (an override has attendees of its
        own); at most `limit` rows, without their description; none of the rows
        `left_out`."""
        ids = bindparam("busy_people", list(people), type_=UUID_ARRAY)
        invited = (
            select(func.array_agg(Attendee.principal_id))
            .where(_answered(self.org_id, ids), Attendee.event_id == CalendarEvent.id)
            .scalar_subquery()
        )
        owners_busy = Calendar.kind.in_(PERSONAL_BUSY_KINDS)
        stmt = (
            select(CalendarEvent, invited, owners_busy)
            .options(defer(CalendarEvent.description, raiseload=True))
            .join(Calendar, Calendar.id == CalendarEvent.calendar_id)
            .where(
                CalendarEvent.org_id == self.org_id,
                CalendarEvent.deleted_at.is_(None),
                Calendar.archived_at.is_(None),
                CalendarEvent.busy.is_(True),
                CalendarEvent.status != EventStatus.CANCELLED,
                reaches(start, end),
                or_(
                    and_(
                        CalendarEvent.space_id
                        == any_(bindparam("busy_spaces", list(spaces), type_=UUID_ARRAY)),
                        owners_busy,
                    ),
                    and_(
                        CalendarEvent.organizer_type == PrincipalType.USER,
                        CalendarEvent.organizer_id == any_(ids),
                    ),
                    CalendarEvent.id.in_(
                        select(Attendee.event_id).where(_answered(self.org_id, ids))
                    ),
                ),
            )
            .order_by(CalendarEvent.starts_at, CalendarEvent.id)
            .limit(limit)
        )
        if left_out:
            kept = bindparam("busy_left_out", list(left_out), type_=UUID_ARRAY)
            stmt = stmt.where(CalendarEvent.id != all_(kept))
        rows = await self.session.execute(stmt)
        return [
            BusyRow(row[0], [i for i in row[1] or () if i is not None], bool(row[2]))
            for row in rows
        ]

    async def rows_of(self, event_id: uuid.UUID, full: ColumnElement[bool]) -> list[NamedRow]:
        """The live row `event_id` and, for a series, its live overrides, each only if
        it passes `full` (the asker sees it in full); none if the row itself does not.
        One statement: an id one may not see costs what an unknown id costs."""
        stmt = select(
            CalendarEvent.id,
            CalendarEvent.series_id,
            CalendarEvent.recurrence_id,
            CalendarEvent.rrule.is_not(None) | (func.cardinality(CalendarEvent.rdates) > 0),
        ).where(
            CalendarEvent.org_id == self.org_id,
            CalendarEvent.deleted_at.is_(None),
            or_(CalendarEvent.id == event_id, CalendarEvent.series_id == event_id),
            full,
        )
        found = [
            NamedRow(row[0], row[1], row[2], bool(row[3]))
            for row in await self.session.execute(stmt)
        ]
        return found if any(row.id == event_id for row in found) else []


def _answered(org_id: uuid.UUID, ids: BindParameter[Sequence[uuid.UUID]]) -> ColumnElement[bool]:
    """Attendee rows of `ids` (people) that did not decline."""
    return and_(
        Attendee.org_id == org_id,
        Attendee.principal_type == PrincipalType.USER,
        Attendee.principal_id == any_(ids),
        Attendee.response != Response.DECLINED,
    )
