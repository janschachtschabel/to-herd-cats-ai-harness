"""What an agent's calendar tools see (plan M10 decision 20, reading part; task 18).

The tools read as the call's actor (a run's: the asking person held to its read scope,
`agents/actor.py`), on the lists' rule (`sight.listed_events_sql`, never admin power,
C1), only in spaces AI may read at the caller's data location
(`ai/policy_filters.ai_space_ids`, in the statement). For each event it decides
**before** the space's rule whether it is the asking person's own (`personal`):

- **Own**: it lies in a personal space, or she sees it in full only as its organiser or
  an attendee (she does not read its space, or it is private). That holds for every
  agent, her personal agent too (a member of her personal space, which would read it
  by the space's rule). Own events are readable only where she is alone with the
  agent (`alone_with`, the place `ALONE`): there as she sees them herself, and a result
  holding any marks the run (`Reads.personal`, journaled `read.personal`: the whole
  result, not line by line, so not in `personal_mark.MARKS_LINES`). Anywhere else
  they are busy times only (`BUSY`), and only those the run reaches anyway.
- **Of a space**: the space's rule within the run's read scope; a private event is
  always busy only (its attendees' content is theirs: own, above).

**The one exception to `core/access.py`** (decision 20): another agent's read scope
leaves out the person's personal space (and the spaces of events she only attends),
so where she is alone with the agent the events are read with **her actor without the
run's scope** (`_unscoped`), and the run's scope is applied here, per row, to whatever
is not hers. This module is the only place that builds that actor
(`tests/test_agent_calendar_sight_only.py`); never repeat it elsewhere.

`/mcp` (task 20) calls the same tools without `alone_with`: nothing is own there but
busy times.
"""

import uuid
from dataclasses import dataclass, field, replace
from datetime import datetime

from sqlalchemy import and_

from app.core import pagination
from app.core.access import member_space_ids
from app.core.actor import Actor
from app.core.pagination import PageParams, decode_id_cursor
from app.modules.agents.toolbox.base import CallContext
from app.modules.ai.policy_filters import ai_space_ids
from app.modules.calendars import sight, window
from app.modules.calendars.agent_sight_repository import AgentSightRepository, ListedCalendar
from app.modules.calendars.event_models import CalendarEvent
from app.modules.calendars.event_schemas import OccurrenceOut
from app.modules.calendars.sight import Sight
from app.modules.spaces.models import Space


@dataclass(frozen=True, slots=True)
class Shown:
    """An event (or an occurrence of it) as the tool may show it: `own` when it is
    the asking person's own, shown in full (only where she is alone with the agent)."""

    sight: Sight
    own: bool


@dataclass(slots=True)
class AgentSight:
    ctx: CallContext
    reader: Actor  # the call's actor; alone with the asker: hers without the run's scope
    alone: bool
    personal_spaces: frozenset[uuid.UUID]
    shown: dict[uuid.UUID, Shown] = field(default_factory=dict)  # what `judge` decided

    def in_scope(self, space_id: uuid.UUID) -> bool:
        """Whether the run's read scope holds the space (a call without one: yes)."""
        scope = self.ctx.actor.read_scope
        return scope is None or scope.cap(space_id) is not None

    def personal(self, event: CalendarEvent, *, reads: bool, attends: bool) -> bool:
        """Whether the event is the asking person's own (see the module's docstring):
        decided from the reader's row before the space's rule."""
        if event.space_id in self.personal_spaces:
            return True
        alone = sight.of(self.reader, event, reads=reads, attends=False, named=False)
        return attends and alone is not Sight.FULL

    def sight(self, event: CalendarEvent, *, reads: bool, attends: bool) -> Sight:
        """How much of the event the tool shows (`reads`, `attends`: the reader's)."""
        if self.personal(event, reads=reads, attends=attends):
            if self.alone:
                return sight.of(self.reader, event, reads=reads, attends=attends, named=False)
            return Sight.BUSY if reads or attends else Sight.NONE
        in_scope = reads and self.in_scope(event.space_id)
        return sight.of(self.reader, event, reads=in_scope, attends=False, named=False)

    def judge(self, event: CalendarEvent, reads: bool, attends: bool) -> Sight:
        """`sight`, noted per event for the tool (`shown`)."""
        found = self.sight(event, reads=reads, attends=attends)
        own = found is Sight.FULL and self.personal(event, reads=reads, attends=attends)
        self.shown[event.id] = Shown(found, own)
        return found

    def notes(self, space_id: uuid.UUID) -> bool:
        """Whether the run notes the space as read (`Reads.spaces`): every space within
        its read scope; an own event's space outside it is the person's, carried by the
        mark instead (noting it would end the run: `agents/actor.allowed_actor`)."""
        return self.in_scope(space_id)

    async def calendars(self, params: PageParams) -> pagination.Page[ListedCalendar]:
        """The calendars of the spaces the reader belongs to that AI may read here:
        within the run's scope, and alone with the asker her personal ones too."""
        org_id = self.ctx.actor.org_id
        after = decode_id_cursor(params.cursor) if params.cursor else None
        spaces = member_space_ids(self.reader).where(
            Space.id.in_(ai_space_ids(org_id, self.ctx.location))
        )
        scope = self.ctx.actor.read_scope
        if scope is not None:
            spaces = spaces.where(Space.id.in_(sorted({*scope.ids(), *self.personal_spaces})))
        rows = await AgentSightRepository(self.ctx.session, org_id).calendars(
            spaces, after, params.limit + 1
        )
        return pagination.id_page(rows, params.limit, lambda row: row.calendar.id)

    async def window(
        self,
        start: datetime,
        end: datetime,
        *,
        calendar_id: uuid.UUID | None,
        params: PageParams,
        viewer_zone: str,
    ) -> pagination.Page[OccurrenceOut]:
        """A page of the occurrences in `[start, end)` the tool may show; `shown` holds
        the decision per event."""
        return await window.list_window(
            self.ctx.session,
            self.reader,
            start=start,
            end=end,
            calendar_ids=[calendar_id] if calendar_id is not None else None,
            space_id=None,
            mine=False,
            query=None,
            params=params,
            viewer_zone=viewer_zone,
            among=ai_space_ids(self.ctx.actor.org_id, self.ctx.location),
            judge=self.judge,
        )

    async def event(self, event_id: uuid.UUID) -> tuple[CalendarEvent, Shown] | None:
        """The event by id if the tool may show any of it (else None, like an unknown
        id)."""
        reader = self.reader
        rule = and_(
            sight.listed_events_sql(reader),
            CalendarEvent.space_id.in_(ai_space_ids(reader.org_id, self.ctx.location)),
        )
        repo = AgentSightRepository(self.ctx.session, reader.org_id)
        found = await repo.find(event_id, rule, sight.reads_sql(reader), sight.attends_sql(reader))
        if found is None:
            return None
        event, reads, attends = found
        if self.judge(event, reads, attends) is Sight.NONE:
            return None
        return event, self.shown[event.id]


def _unscoped(actor: Actor) -> Actor:
    """The asking person's actor without the run's scope: the one exception to
    `core/access.py` (see the module's docstring). Only `for_call` calls it, and only
    where she is alone with the agent."""
    return replace(actor, read_scope=None, write_scope=None)


async def for_call(ctx: CallContext, *, alone_with: uuid.UUID | None) -> AgentSight:
    """What the call's tools see. `alone_with`: the asking person, where she is alone
    with the agent (`CallContext.alone_with`); only then are her own events readable."""
    if alone_with is not None and alone_with != ctx.actor.principal.id:
        raise ValueError("alone_with names the person the call acts for")
    reader = _unscoped(ctx.actor) if alone_with is not None else ctx.actor
    repo = AgentSightRepository(ctx.session, ctx.actor.org_id)
    personal = await repo.personal_spaces(member_space_ids(reader))
    return AgentSight(ctx, reader, alone_with is not None, personal)
