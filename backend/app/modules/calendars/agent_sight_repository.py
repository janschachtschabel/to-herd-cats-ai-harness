"""SQL for what an agent's calendar tools read (`agent_sight.py`). Every statement is
scoped by the organisation, leaves out archived calendars and tombstones, and takes who
may see what as SQL (`sight.py`, `core/access.py`, `ai/policy_filters.py`)."""

import uuid
from dataclasses import dataclass

from sqlalchemy import and_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.access import member_space_ids
from app.core.actor import Actor
from app.modules.calendars import sight
from app.modules.calendars.event_models import CalendarEvent
from app.modules.calendars.models import Calendar
from app.modules.calendars.sight import Kinds, SpaceIds
from app.modules.spaces.models import Space, SpaceKind


@dataclass(frozen=True, slots=True)
class ListedCalendar:
    calendar: Calendar
    space_name: str
    space_kind: SpaceKind


class AgentSightRepository:
    def __init__(self, session: AsyncSession, org_id: uuid.UUID) -> None:
        self.session = session
        self.org_id = org_id

    async def personal_spaces(self, reader: Actor) -> frozenset[uuid.UUID]:
        """The personal spaces the reader belongs to (`member_space_ids`)."""
        stmt = select(Space.id).where(
            Space.org_id == self.org_id,
            Space.kind == SpaceKind.PERSONAL,
            Space.id.in_(member_space_ids(reader)),
        )
        return frozenset((await self.session.scalars(stmt)).all())

    async def calendars(
        self,
        reader: Actor,
        among: SpaceIds,
        only: frozenset[uuid.UUID] | None,
        after: uuid.UUID | None,
        limit: int,
        kinds: Kinds | None = None,
        calendar_id: uuid.UUID | None = None,
    ) -> list[ListedCalendar]:
        """Calendars that are not archived (with `kinds`, of those kinds; with
        `calendar_id`, that one), of the spaces the reader belongs to among `among`
        (and, with `only`, among those), by id, with their space's name and kind."""
        spaces = member_space_ids(reader).where(Space.id.in_(among))
        if only is not None:
            spaces = spaces.where(Space.id.in_(sorted(only)))
        stmt = (
            select(Calendar, Space.name, Space.kind)
            .join(Space, Space.id == Calendar.space_id)
            .where(
                Calendar.org_id == self.org_id,
                Calendar.archived_at.is_(None),
                Calendar.space_id.in_(spaces),
            )
            .order_by(Calendar.id)
            .limit(limit)
        )
        if after is not None:
            stmt = stmt.where(Calendar.id > after)
        if kinds is not None:
            stmt = stmt.where(Calendar.kind.in_([kind.value for kind in kinds]))
        if calendar_id is not None:
            stmt = stmt.where(Calendar.id == calendar_id)
        rows = await self.session.execute(stmt)
        return [ListedCalendar(row[0], row[1], SpaceKind(row[2])) for row in rows]

    async def find(
        self, event_id: uuid.UUID, reader: Actor, among: SpaceIds, kinds: Kinds | None = None
    ) -> tuple[CalendarEvent, bool, bool] | None:
        """The live event if the reader lists it (`sight.listed_events_sql`, never admin
        power) in a space among `among` (with `kinds`, in a calendar of those kinds),
        with whether the reader reads its space and whether it attends it, in one
        statement."""
        rule = and_(sight.listed_events_sql(reader), CalendarEvent.space_id.in_(among))
        if kinds is not None:
            rule = and_(rule, Calendar.kind.in_([kind.value for kind in kinds]))
        stmt = (
            select(CalendarEvent, sight.reads_sql(reader), sight.attends_sql(reader))
            .join(Calendar, Calendar.id == CalendarEvent.calendar_id)
            .where(
                CalendarEvent.org_id == self.org_id,
                CalendarEvent.id == event_id,
                CalendarEvent.deleted_at.is_(None),
                Calendar.archived_at.is_(None),
                rule,
            )
        )
        row = (await self.session.execute(stmt)).first()
        return None if row is None else (row[0], bool(row[1]), bool(row[2]))
