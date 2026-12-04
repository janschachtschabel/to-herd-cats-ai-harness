"""What the calendar's proposing and writing tools check before they write (plan M10
decision 20, task 19; `calendar_writing.py`).

- **What a call finds** is what the reading tools see (`calendar_reading.sight_of`,
  `calendars/agent_sight.py`): a calendar they would list, an event they show in full
  (a private event of others is busy only: `event.private`, never touched).
- **Her own** (a calendar of her personal space, nothing else: an event she only
  attends in a team's calendar is written by that space's rule or not at all): written
  only where she is alone with the agent, always after her release of exactly that
  call (`Owed.release`, asked by `writing.effect`), then with her actor scoped to that
  space (`AgentSight.writer`). A team's calendar: only where the space lets agents
  write directly (`agent_write_policy = direct`, else the hint to `propose_event`) and
  `calendar.write` for the run's actor, written with it.
- **Where it goes**: the space's audience (`writing.leaks_into`, which also asks the
  release under the personal mark), her own calendar: no draft read
  (`writing.carries_draft`); and every person the content reaches (the invitees,
  already or now, of the row, its series and, for a change of the whole or the rest of
  a series, every override; the organiser) must read every space the run read
  (`LEAKS`).
- **A linked calendar** (`external`) is the data location `external` (I18): a run
  whose read spaces' strictest policy excludes it writes nothing there
  (`copy_out_for`), and what it writes elsewhere is not copied out (`copy_out`).
"""

import uuid
from dataclasses import dataclass

from app.core.access import Action, can
from app.modules.agents.read_policy import reads_allowed_at
from app.modules.agents.scope_repository import ScopeRepository
from app.modules.agents.toolbox.base import CallContext, Subject, ToolContext
from app.modules.agents.toolbox.calendar_reading import sight_of
from app.modules.agents.toolbox.writing import (
    LEAKS,
    carries_draft,
    leaks_into,
    spaces_read,
)
from app.modules.ai.models import DataLocation
from app.modules.calendars.agent_sight import AgentSight
from app.modules.calendars.attendee_lists import Invitee, Kind
from app.modules.calendars.event_models import CalendarEvent
from app.modules.calendars.linked_writes import write_refusal
from app.modules.calendars.models import CalendarKind
from app.modules.calendars.repository import CalendarRepository
from app.modules.calendars.sight import Sight
from app.modules.proposals.service import ProposalService

PROPOSE_INSTEAD = (
    "Not allowed here: this space does not let agents write events directly. Use "
    "propose_event instead; the person decides."
)
OWN_ONLY_ALONE = (
    "Not here: this is the person's own calendar (or her own event). You write it only "
    "in your conversation alone with her, after her release of exactly this call."
)
ADDRESSES_REFUSED = (
    "Only people and agents of the system can be invited here (type user or agent with "
    "their id). Addresses are added with invite_external."
)
LINKED_REFUSED = (
    "Not allowed: this calendar is linked with a provider outside the system, and what "
    "you have read in this run may not go outside (the AI policy of its spaces)."
)
NOT_DELIVERED = (
    "Not possible: addresses are added only to an event in a calendar linked both ways "
    "with Google, which tells them."
)
PRIVATE = "Not allowed (event.private): you see only that this time is busy."


@dataclass(frozen=True, slots=True)
class Target:
    """Where a call writes: the space, the calendar's kind, whether it is the asking
    person's own, and what the call saw (its writer)."""

    sight: AgentSight
    space_id: uuid.UUID
    calendar_id: uuid.UUID
    kind: CalendarKind
    own: bool

    def subject(self, kind: str, object_id: uuid.UUID, version: int) -> Subject:
        """The release's subject; her own: no space to judge (she writes it herself)."""
        return Subject(kind, object_id, version, None if self.own else self.space_id)


async def copy_out_for(ctx: CallContext) -> bool:
    """Whether what the run read may go to a linked calendar (`DataLocation.EXTERNAL`,
    I18): what it writes is copied out only then."""
    allowed = await reads_allowed_at(
        ctx.session, ctx.actor.org_id, ctx.reads, DataLocation.EXTERNAL
    )
    return allowed is True


async def calendar_target(ctx: CallContext, calendar_id: uuid.UUID) -> Target | None:
    seen = await sight_of(ctx)
    found = await seen.calendar(calendar_id)
    if found is None:
        return None
    calendar = found.calendar
    kind = CalendarKind(calendar.kind)
    return Target(seen, calendar.space_id, calendar.id, kind, seen.own(calendar.space_id))


async def event_target(
    ctx: CallContext, event_id: uuid.UUID
) -> tuple[CalendarEvent, Target] | str | None:
    """The event and where it is; `PRIVATE` for one seen busy only; None: not found."""
    seen = await sight_of(ctx)
    found = await seen.event(event_id)
    if found is None:
        return None
    event, shown = found
    if shown.sight is not Sight.FULL:
        return PRIVATE
    own = seen.own(event.space_id)
    kind = await _kind(ctx, event.calendar_id)
    return event, Target(seen, event.space_id, event.calendar_id, kind, own)


async def _kind(ctx: CallContext, calendar_id: uuid.UUID) -> CalendarKind:
    kind = await CalendarRepository(ctx.session, ctx.actor.org_id).kind_of(calendar_id)
    return kind or CalendarKind.LOCAL


async def may_write(ctx: ToolContext, target: Target) -> str | None:
    """Why the run may not write there (None: it may)."""
    if target.own:
        if not target.sight.alone:
            return OWN_ONLY_ALONE
    else:
        if not await ProposalService(ctx.session).agent_writes_directly(ctx.actor, target.space_id):
            return PROPOSE_INSTEAD
        if not await can(ctx.session, ctx.actor, Action.CALENDAR_WRITE, target.space_id):
            return "Not allowed here."
    if await write_refusal(ctx.session, ctx.actor, target.calendar_id) is not None:
        return "Refused (calendar.read_only)."
    return await may_go_outside(ctx, target)


async def may_go_outside(ctx: CallContext, target: Target) -> str | None:
    if target.kind is CalendarKind.EXTERNAL and not await copy_out_for(ctx):
        return LINKED_REFUSED
    return None


def addresses_in(invitees: list[Invitee]) -> str | None:
    if any(i.kind is Kind.EMAIL for i in invitees):
        return ADDRESSES_REFUSED
    return None


async def audience(
    ctx: CallContext, target: Target, people: set[uuid.UUID], *, release_own: bool = True
) -> str | None:
    """Why what the run read may not reach the event's readers (None: it may); a write
    into her own calendar asks her release besides (`release_own`; a proposal is hers to
    decide anyway)."""
    if target.own:
        why = await carries_draft(ctx)
    else:
        why = await leaks_into(ctx, target.space_id)
    if why is not None:
        return why
    read = await spaces_read(ctx)
    if read and people:
        repo = ScopeRepository(ctx.session, ctx.actor.org_id)
        if not read <= await repo.read_by_all(read, frozenset(people)):
            return LEAKS
    if release_own and target.own and isinstance(ctx, ToolContext):
        ctx.owed.release = True  # her own calendar: always her release first
    return None


def people_in(invitees: list[Invitee]) -> set[uuid.UUID]:
    return {i.id for i in invitees if i.kind is Kind.USER and i.id is not None}
