"""Event proposals (plan M10 decision 20, task 19): an agent's run proposes an event to
the person who asked it; she alone sees it (in the activity and dashed in her
calendar) and decides.

- `propose` (the tool `propose_event`, which judged before whether the run may see the
  calendar and write there by its rules): the times checked as for making an event
  (`event_times.check`, 422 with the problem's code), people and agents of the system
  only as attendees, open for 14 days (`EXPIRES_AFTER`); she is told
  (`event_proposal`, announced as the agent).
- Lists: only her own open proposals that have not expired. Reading by id: those, and
  her decided ones until they go (their `state` and, accepted, the `event_id` made;
  review M10c-A-6). Anyone else's, an admin's included, and an open one expired answer
  404 `event_proposal.not_found`.
- `accept` at the `version` read: the event is made as hers, with her rights as they
  are now (`EventService.create`: `calendar.write`, a calendar she may see and write;
  then the attendees through `InvitationService.set_attendees`, which judges whom she
  may invite), with the AI mark (`created_by_run_id`, the proposing run) and the
  proposal's `copy_out` (I18: what the run had read decides whether a mirror copy may
  take it out until a person changes it). A refusal leaves the proposal open.
  `reject` likewise. A stale version answers 409 `event_proposal.version_conflict`,
  one decided already 409 `event_proposal.decided`, one expired 409
  `event_proposal.expired`.
"""

import uuid
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import datetime, timedelta

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.access import Action, can
from app.core.actor import Actor
from app.core.clock import SYSTEM_CLOCK, Clock
from app.core.errors import Conflict, NotFound, ValidationFailed
from app.core.outbox import EventActor
from app.core.pagination import Page, PageParams, decode_id_cursor, id_page
from app.core.principal import Principal, PrincipalType
from app.modules.calendars.attendee_lists import Invitee, Kind
from app.modules.calendars.event_models import CalendarEvent, EventVisibility
from app.modules.calendars.event_times import Times, check
from app.modules.calendars.events import EventService, NewEvent
from app.modules.calendars.invitations import InvitationService
from app.modules.calendars.models import Calendar
from app.modules.calendars.proposal_models import (
    MAX_PROPOSAL_ATTENDEES,
    CalendarEventProposal,
    EventProposalState,
)
from app.modules.calendars.proposal_repository import ProposalRepository
from app.modules.directory.repository import DirectoryRepository
from app.modules.messaging.notifications import announce_as, withdrawn_as

EXPIRES_AFTER = timedelta(days=14)


@dataclass(frozen=True, slots=True)
class Proposed:
    """The event a run proposes, as a client would make it."""

    title: str
    times: Times
    description: str = ""
    location: str = ""
    visibility: EventVisibility = EventVisibility.DEFAULT
    busy: bool | None = None  # None: busy unless all-day
    attendees: tuple[Invitee, ...] = ()


def proposal_not_found() -> NotFound:
    return NotFound(code="event_proposal.not_found")


class ProposalService:
    def __init__(self, session: AsyncSession, clock: Clock = SYSTEM_CLOCK) -> None:
        self.session = session
        self.clock = clock

    async def propose(
        self,
        actor: Actor,
        calendar: Calendar,
        proposed: Proposed,
        *,
        agent_id: uuid.UUID,
        run_id: uuid.UUID,
        copy_out: bool,
    ) -> CalendarEventProposal:
        """A proposal to the person `actor` acts for (a run's asker), told to her."""
        if any(i.kind is Kind.EMAIL or i.id is None for i in proposed.attendees):
            raise ValidationFailed(code="event_proposal.address_refused")
        if len(proposed.attendees) > MAX_PROPOSAL_ATTENDEES:
            raise ValidationFailed(code="event_proposal.too_many_attendees")
        checked = check(proposed.times, calendar.time_zone)
        now = self.clock.now()
        repo = ProposalRepository(self.session, actor.org_id)
        proposal = await repo.add(
            CalendarEventProposal(
                org_id=actor.org_id,
                user_id=actor.principal.id,
                agent_id=agent_id,
                run_id=run_id,
                calendar_id=calendar.id,
                title=proposed.title,
                description=proposed.description,
                location=proposed.location,
                all_day=proposed.times.all_day,
                starts_at=checked.starts_at,
                ends_at=checked.ends_at,
                tzid=checked.tzid,
                rrule=checked.rrule,
                visibility=proposed.visibility,
                busy=(not proposed.times.all_day) if proposed.busy is None else proposed.busy,
                attendees=[{"type": i.kind.value, "id": str(i.id)} for i in proposed.attendees],
                copy_out=copy_out,
                state=EventProposalState.OPEN,
                created_at=now,
                expires_at=now + EXPIRES_AFTER,
                version=1,
            )
        )
        told = await repo.tell(proposal)
        if told is not None:
            by = EventActor(actor.org_id, Principal.agent(agent_id))
            await announce_as(self.session, by, None, told)
        return proposal

    async def page(
        self,
        actor: Actor,
        params: PageParams,
        *,
        start: datetime | None = None,
        end: datetime | None = None,
    ) -> Page[CalendarEventProposal]:
        after = decode_id_cursor(params.cursor) if params.cursor else None
        rows = await ProposalRepository(self.session, actor.org_id).open_page(
            actor.principal.id,
            self.clock.now(),
            after=after,
            limit=params.limit + 1,
            start=start,
            end=end,
        )
        return id_page(rows, params.limit, lambda row: row.id)

    async def names(
        self, actor: Actor, proposals: Iterable[CalendarEventProposal]
    ) -> dict[tuple[str, uuid.UUID], str]:
        """The names of the proposals' invitees (a proposal is its person's alone, and
        she becomes the event's organiser): people as the accepted event's attendee list
        would show them; agents only with `ai.use` and as the directory lets her name
        them (`nameable`), else null (review RC19-2: a run may name any id)."""
        invited = [(a["type"], uuid.UUID(a["id"])) for p in proposals for a in p.attendees]
        if not invited:
            return {}
        users = {i for kind, i in invited if kind == PrincipalType.USER}
        agents = {i for kind, i in invited if kind == PrincipalType.AGENT}
        if agents and not await can(self.session, actor, Action.AI_USE):
            agents = set()
        return await DirectoryRepository(self.session).names(
            actor.org_id, users, agents, viewer=actor.principal.id
        )

    async def get(self, actor: Actor, proposal_id: uuid.UUID) -> CalendarEventProposal:
        found = await ProposalRepository(self.session, actor.org_id).own(
            actor.principal.id, proposal_id
        )
        decided = found is not None and found.state != EventProposalState.OPEN
        if found is None or not (decided or self._open(found)):
            raise proposal_not_found()
        return found

    async def accept(self, actor: Actor, proposal_id: uuid.UUID, *, version: int) -> CalendarEvent:
        proposal = await self._deciding(actor, proposal_id, version)
        events = EventService(self.session)
        event = await events.create(
            actor,
            proposal.calendar_id,
            NewEvent(
                title=proposal.title,
                times=_times(proposal),
                description=proposal.description,
                location=proposal.location,
                visibility=EventVisibility(proposal.visibility),
                busy=proposal.busy,
                run_id=proposal.run_id,
                copy_out=proposal.copy_out,
            ),
        )
        invitees = [Invitee(Kind(a["type"]), uuid.UUID(a["id"])) for a in proposal.attendees]
        if invitees:
            event = await InvitationService(self.session).set_attendees(
                actor, event.id, invitees, version=event.version, run_copy_out=proposal.copy_out
            )
        proposal.state = EventProposalState.ACCEPTED
        proposal.event_id = event.id
        await self._decided(actor, proposal)
        return event

    async def reject(
        self, actor: Actor, proposal_id: uuid.UUID, *, version: int
    ) -> CalendarEventProposal:
        proposal = await self._deciding(actor, proposal_id, version)
        proposal.state = EventProposalState.REJECTED
        await self._decided(actor, proposal)
        return proposal

    async def _decided(self, actor: Actor, proposal: CalendarEventProposal) -> None:
        """Its entry leaves her activity and the calendar's strip in every tab of hers
        (`activity.changed`, ids only; review R19-11)."""
        proposal.version += 1
        await self.session.flush()
        acting = EventActor(actor.org_id, actor.principal)
        await withdrawn_as(self.session, acting, actor.principal.id)

    async def _deciding(
        self, actor: Actor, proposal_id: uuid.UUID, version: int
    ) -> CalendarEventProposal:
        """Her proposal, locked, at the version read, open and not expired."""
        found = await ProposalRepository(self.session, actor.org_id).own(
            actor.principal.id, proposal_id, lock=True
        )
        if found is None:
            raise proposal_not_found()
        if found.version != version:
            raise Conflict(
                "The proposal changed meanwhile",
                code="event_proposal.version_conflict",
                details={"current_version": found.version},
            )
        if found.state != EventProposalState.OPEN:
            raise Conflict("The proposal is decided", code="event_proposal.decided")
        if not self._open(found):
            raise Conflict("The proposal expired", code="event_proposal.expired")
        return found

    def _open(self, proposal: CalendarEventProposal) -> bool:
        return proposal.state == EventProposalState.OPEN and proposal.expires_at > self.clock.now()


def _times(proposal: CalendarEventProposal) -> Times:
    """The stored times as a client sends them (an all-day one by its days)."""
    if proposal.all_day:
        first = proposal.starts_at.date()
        last = (proposal.ends_at - timedelta(days=1)).date()
        return Times(all_day=True, first_day=first, last_day=last, rrule=proposal.rrule)
    return Times(
        starts_at=proposal.starts_at,
        ends_at=proposal.ends_at,
        tzid=proposal.tzid,
        rrule=proposal.rrule,
    )
