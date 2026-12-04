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
is not hers. Its one other use (task 19, `writer`): the writing tools write a calendar
of her personal space, only where she is alone with the agent and released exactly
that call, with her actor scoped to exactly that space (her principal, `read_scope`
and `write_scope` that one space: admin power stays capped, nothing else is
reachable); everywhere else with the run's actor. This module is the only place that
builds either actor (`tests/test_agent_calendar_sight_only.py`); never repeat it
elsewhere.

Where she is alone with the agent, her own rows the agent may not read for its read
scope (she organises or attends them in a space she reads, outside the scope: not
own, and not in the scope) are left out, and counted (`left_out`, review R18-5) so the
tool can say how many; nowhere else.

The module takes plain values (the session, the call's actor, its data location),
never an agent's context: `calendars` does not depend on `agents` (review R18-4); its
SQL is `agent_sight_repository.py`'s and `sight.py`'s.

**A client from outside** (a token at `/mcp`, plan M10 decision 21, task 20:
`for_client`) is no run and no place: nothing is the person's own there. It reads by
the lists' rule within the token's spaces alone (its actor's read scope, never admin
power), a private event always busy (its organiser's and attendees' tokens too), an
event the person only attends (organises or is invited to, outside the spaces she
reads there) not at all, and no mirrored calendar (`external`: a provider's content
would pass on to a third client); in the statement, like the AI policy for the
organisation's data location of external clients.
"""

import uuid
from dataclasses import dataclass, field, replace
from datetime import datetime

from sqlalchemy.ext.asyncio import AsyncSession

from app.core import pagination
from app.core.actor import Actor, ReadScope, WriteScope
from app.core.pagination import PageParams, decode_id_cursor
from app.core.permissions import SpaceRole
from app.modules.ai.models import DataLocation
from app.modules.ai.policy_filters import ai_space_ids
from app.modules.calendars import sight, window
from app.modules.calendars.agent_sight_repository import AgentSightRepository, ListedCalendar
from app.modules.calendars.event_models import CalendarEvent
from app.modules.calendars.event_schemas import OccurrenceOut
from app.modules.calendars.models import CalendarKind
from app.modules.calendars.sight import Kinds, Sight, SpaceIds

# The kinds of calendar a client from outside is served (decision 21: no `external`).
SERVED_OUTSIDE: Kinds = (CalendarKind.LOCAL, CalendarKind.SUBSCRIPTION)


@dataclass(frozen=True, slots=True)
class Shown:
    """An event (or an occurrence of it) as the tool may show it: `personal` when it is
    the asking person's own (read as hers, not by its space's rule), `own` when it is
    shown in full as hers (only where she is alone with the agent: it marks the run)."""

    sight: Sight
    personal: bool

    @property
    def own(self) -> bool:
        return self.personal and self.sight is Sight.FULL


@dataclass(slots=True)
class AgentSight:
    session: AsyncSession
    actor: Actor  # the call's actor (a run's: the asker held to its read scope)
    location: DataLocation
    reader: Actor  # the call's actor; alone with the asker: hers without the run's scope
    alone: bool
    personal_spaces: frozenset[uuid.UUID]
    shown: dict[uuid.UUID, Shown] = field(default_factory=dict)  # what `judge` decided
    left_out: set[uuid.UUID] = field(default_factory=set)  # her rows outside the scope
    outside: bool = False  # a client from outside (`for_client`): nothing is her own

    @property
    def kinds(self) -> Kinds | None:
        """The kinds of calendar served (None: every kind)."""
        return SERVED_OUTSIDE if self.outside else None

    def in_scope(self, space_id: uuid.UUID) -> bool:
        """Whether the run's read scope holds the space (a call without one: yes)."""
        scope = self.actor.read_scope
        return scope is None or scope.cap(space_id) is not None

    def personal(self, event: CalendarEvent, *, reads: bool, attends: bool) -> bool:
        """Whether the event is the asking person's own (see the module's docstring):
        decided from the reader's row before the space's rule; never for a client
        from outside."""
        if self.outside:
            return False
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
        """`sight`, noted per event for the tool (`shown`); alone with her, a row of
        hers left out for the scope counts in `left_out` (a series once)."""
        found = self.sight(event, reads=reads, attends=attends)
        personal = self.personal(event, reads=reads, attends=attends)
        self.shown[event.id] = Shown(found, personal)
        if self.alone and attends and found is Sight.NONE:
            self.left_out.add(event.series_id or event.id)
        return found

    @property
    def _among(self) -> SpaceIds:
        """The spaces AI may read at the call's data location."""
        return ai_space_ids(self.actor.org_id, self.location)

    @property
    def _only(self) -> frozenset[uuid.UUID] | None:
        scope = self.actor.read_scope
        return None if scope is None else frozenset({*scope.ids(), *self.personal_spaces})

    async def calendars(self, params: PageParams) -> pagination.Page[ListedCalendar]:
        """The calendars of the spaces the reader belongs to that AI may read here:
        within the run's scope, and alone with the asker her personal ones too."""
        after = decode_id_cursor(params.cursor) if params.cursor else None
        repo = AgentSightRepository(self.session, self.actor.org_id)
        rows = await repo.calendars(
            self.reader, self._among, self._only, after, params.limit + 1, self.kinds
        )
        return pagination.id_page(rows, params.limit, lambda row: row.calendar.id)

    async def calendar(self, calendar_id: uuid.UUID) -> ListedCalendar | None:
        """The calendar by id if `calendars` would list it (else None, like an unknown
        id); a writing tool's target (task 19)."""
        repo = AgentSightRepository(self.session, self.actor.org_id)
        rows = await repo.calendars(
            self.reader, self._among, self._only, None, 1, self.kinds, calendar_id
        )
        return rows[0] if rows else None

    def own(self, space_id: uuid.UUID) -> bool:
        """Whether the space is the asking person's personal one (its calendars are
        hers: a tool writes there only alone with her and with her release)."""
        return space_id in self.personal_spaces

    def writer(self, space_id: uuid.UUID, *, released: bool) -> Actor:
        """The actor a writing tool writes with (plan M10 decision 20, task 19): for a
        calendar of her personal space, alone with her and with her release of exactly
        this call, her actor scoped to exactly that space (`_narrowed`); anything else,
        the call's actor with the run's scope."""
        if self.alone and released and self.own(space_id):
            return _narrowed(self.actor, space_id)
        return self.actor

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
        the decision per event, `left_out` her rows left out for the scope."""
        return await window.list_window(
            self.session,
            self.reader,
            start=start,
            end=end,
            calendar_ids=[calendar_id] if calendar_id is not None else None,
            space_id=None,
            mine=False,
            query=None,
            params=params,
            viewer_zone=viewer_zone,
            among=self._among,
            judge=self.judge,
            kinds=self.kinds,
        )

    async def event(self, event_id: uuid.UUID) -> tuple[CalendarEvent, Shown] | None:
        """The event by id if the tool may show any of it (else None, like an unknown
        id)."""
        repo = AgentSightRepository(self.session, self.reader.org_id)
        found = await repo.find(event_id, self.reader, self._among, self.kinds)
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


def _narrowed(actor: Actor, space_id: uuid.UUID) -> Actor:
    """The asking person's actor held to exactly her personal space (`writer`): her
    principal (a linked calendar's person, M10b-A-4), her rights there and nowhere
    else; a scope, so admin power stays capped (`sight.admin_power`)."""
    drafts = actor.read_scope.drafts if actor.read_scope is not None else True
    return replace(
        actor,
        read_scope=ReadScope.of({space_id: SpaceRole.ADMIN}, drafts=drafts),
        write_scope=WriteScope.of({space_id}),
    )


async def for_call(
    session: AsyncSession,
    actor: Actor,
    location: DataLocation,
    *,
    alone_with: uuid.UUID | None,
) -> AgentSight:
    """What the call's tools see, for the call's actor at its data location.
    `alone_with`: the asking person, where she is alone with the agent (an agent's
    `CallContext.alone_with`); only then are her own events readable."""
    if alone_with is not None and alone_with != actor.principal.id:
        raise ValueError("alone_with names the person the call acts for")
    reader = _unscoped(actor) if alone_with is not None else actor
    personal = await AgentSightRepository(session, actor.org_id).personal_spaces(reader)
    return AgentSight(session, actor, location, reader, alone_with is not None, personal)


async def for_client(session: AsyncSession, actor: Actor, location: DataLocation) -> AgentSight:
    """What a client from outside sees (a token at `/mcp`; see the module's docstring):
    the token's actor at the data location of external clients, nothing as her own."""
    return AgentSight(session, actor, location, actor, False, frozenset(), outside=True)
