"""The calendar's proposing and writing tools (plan M10 decision 20, task 19).

- `propose_event` (level 2): an event proposed to the asking person, in a calendar the
  tool sees (`calendars/proposals.py`): she alone sees it and decides; accepted, it is
  made as hers with her rights then. Its content goes where the calendar's readers
  read it, so the audience rule holds as for a write (`calendar_write_checks.audience`,
  the release under the personal mark included), but no direct-write policy and no
  right of the run's: hers count when she accepts.
- `create_event`, `update_event` (level 3): written directly (`calendar_write_checks.
  may_write`: `agent_write_policy = direct` and `calendar.write` in a team's space,
  with the run's actor; a calendar of her personal space only alone with her and after
  her release, with her actor held to that space, `AgentSight.writer`), people and
  agents of the system as attendees only. An update names its event at the `version`
  read; a stale one is a tool error (409 `event.version_conflict`), and the people it
  reaches (invitees, those already invited, the organiser, the overrides of a series
  write) count for the audience. Attendees with `scope=this` or `following` and no
  other field go onto the occurrence's new override or the part split off, as a
  person's PATCH makes them (an occurrence with an override already: 409
  `event.occurrence_overridden`, its own id names it; review M10c-A-5). A run's event
  is organised by the asking person and carries the AI mark (its run,
  `created_by_run_id`). A call run twice never makes two because the journal replays
  it; its UID, keyed by the call (`ToolContext.key`), is only a backstop (a second
  create is 409 `event.uid_taken`).
- `invite_external` (level 4, never looser than `confirm`: always a person's release of
  exactly these addresses at this version): adds addresses to an event of hers in a
  calendar linked both ways with Google (`DeliveryRepository.delivery`: `provider`, or
  `pending` until its next round), which tells them; only alone with her and only if
  what the run read may go outside.
- A run's write only ever lowers `copy_out` (I18, `copy_out_for`, review R19-1): false
  while what it read may not reach a linked calendar (over a series, its overrides and
  split parts too), so mirror copies leave it out until a person changes it.

Every write goes through `writing.effect` (one savepoint; the release under the mark).
"""

import uuid

from app.core.principal import PrincipalType
from app.modules.agents.toolbox.base import NOT_FOUND, Subject, ToolContext
from app.modules.agents.toolbox.calendar_write_args import (
    CreateEventArgs,
    InviteExternalArgs,
    ProposeEventArgs,
    UpdateEventArgs,
)
from app.modules.agents.toolbox.calendar_write_checks import (
    NOT_DELIVERED,
    OWN_ONLY_ALONE,
    Target,
    addresses_in,
    audience,
    calendar_target,
    copy_out_for,
    event_target,
    may_go_outside,
    may_write,
    people_in,
)
from app.modules.agents.toolbox.writing import carries_draft, effect, refusal, refused
from app.modules.calendars.attendee_lists import Delivery, Invitee, invitee_of
from app.modules.calendars.attendee_repository import AttendeeRepository
from app.modules.calendars.event_models import CalendarEvent
from app.modules.calendars.event_writes import Scope
from app.modules.calendars.events import EventService, NewEvent
from app.modules.calendars.invitations import InvitationService
from app.modules.calendars.linked_writes import write_refusal
from app.modules.calendars.models import Calendar
from app.modules.calendars.proposals import ProposalService, Proposed
from app.modules.calendars.sync.delivery_repository import DeliveryRepository
from app.runtime.loop import ToolResult

SOURCE = "calendar"
TOLD = (Delivery.PROVIDER, Delivery.PENDING)  # Google tells them (PENDING: next round)
UID_DOMAIN = "agent.herd"


async def propose_event(ctx: ToolContext, args: ProposeEventArgs) -> ToolResult:
    attrs = {"calendar": str(args.calendar_id)}
    target = await calendar_target(ctx, args.calendar_id)
    if target is None:
        return refusal(SOURCE, NOT_FOUND, attrs)
    invitees = args.invitees()
    if why := addresses_in(invitees):
        return refusal(SOURCE, why, attrs)
    if await write_refusal(ctx.session, ctx.actor, target.calendar_id) is not None:
        return refused(SOURCE, "calendar.read_only", attrs)
    if why := await may_go_outside(ctx, target):
        return refusal(SOURCE, why, attrs)
    if why := await audience(ctx, target, people_in(invitees), release_own=False):
        return refusal(SOURCE, why, attrs)
    copy_out = await copy_out_for(ctx)

    async def write() -> ToolResult:
        calendar = await ctx.session.get(Calendar, target.calendar_id)
        assert calendar is not None
        proposed = Proposed(
            title=args.title,
            times=args.times(),
            description=args.description,
            location=args.location,
            visibility=args.visibility,
            busy=args.busy,
            attendees=tuple(invitees),
        )
        proposal = await ProposalService(ctx.session).propose(
            ctx.actor,
            calendar,
            proposed,
            agent_id=ctx.run.agent_id,
            run_id=ctx.run.id,
            copy_out=copy_out,
        )
        return ToolResult(SOURCE, f"Proposal id={proposal.id} made; the person decides.", attrs)

    return await effect(ctx, SOURCE, attrs, write)


async def create_event(ctx: ToolContext, args: CreateEventArgs) -> ToolResult:
    attrs = {"calendar": str(args.calendar_id)}
    target = await calendar_target(ctx, args.calendar_id)
    if target is None:
        return refusal(SOURCE, NOT_FOUND, attrs)
    invitees = args.invitees()
    if why := addresses_in(invitees) or await may_write(ctx, target):
        return refusal(SOURCE, why, attrs)
    if why := await audience(ctx, target, people_in(invitees)):
        return refusal(SOURCE, why, attrs)
    copy_out = await copy_out_for(ctx)
    step, call = (ctx.call.step, ctx.call.id) if ctx.call else (0, "")
    uid = f"{ctx.key('create_event', step, call)}@{UID_DOMAIN}"

    async def write() -> ToolResult:
        actor = target.sight.writer(target.space_id, released=ctx.released)
        new = NewEvent(
            title=args.title,
            times=args.times(),
            description=args.description,
            location=args.location,
            visibility=args.visibility,
            busy=args.busy,
            uid=uid,
            run_id=ctx.run.id,
            copy_out=copy_out,
        )
        event = await EventService(ctx.session).create(actor, target.calendar_id, new)
        if invitees:
            event = await InvitationService(ctx.session).set_attendees(
                actor, event.id, invitees, version=event.version, run_copy_out=copy_out
            )
        return ToolResult(SOURCE, f"Event id={event.id} created (version {event.version}).", attrs)

    return await effect(ctx, SOURCE, attrs, write)


async def update_event(ctx: ToolContext, args: UpdateEventArgs) -> ToolResult:
    attrs = {"event": str(args.event_id)}
    found = await event_target(ctx, args.event_id)
    if found is None or isinstance(found, str):
        return refusal(SOURCE, found or NOT_FOUND, attrs)
    event, target = found
    invitees = args.invitees()
    change = args.change()
    if not change.values and args.attendees is None:
        return refused(SOURCE, "event.no_change", attrs)
    if why := addresses_in(invitees) or await may_write(ctx, target):
        return refusal(SOURCE, why, attrs)
    people = people_in(invitees) | await _people_of(ctx, event, args.scope)
    if why := await audience(ctx, target, people):
        return refusal(SOURCE, why, attrs)
    copy_out = await copy_out_for(ctx)

    async def write() -> ToolResult:
        actor = target.sight.writer(target.space_id, released=ctx.released)
        written: CalendarEvent = event
        version = args.version
        # attendees for one occurrence or the rest go onto its override or the part
        # split off, made as a person's PATCH makes them (review M10c-A-5)
        if change.values or (args.attendees is not None and args.scope is not Scope.ALL):
            changed = await EventService(ctx.session).update(
                actor,
                event.id,
                change,
                scope=args.scope,
                occurrence=args.occurrence,
                version=args.version,
                run_copy_out=copy_out,
            )
            written, version = changed.event, changed.event.version
        if args.attendees is not None:
            kept = await _addresses_of(ctx, written)
            written = await InvitationService(ctx.session).set_attendees(
                actor, written.id, [*kept, *invitees], version=version, run_copy_out=copy_out
            )
        text = f"Event id={written.id} changed (version {written.version})."
        return ToolResult(SOURCE, text, attrs)

    return await effect(ctx, SOURCE, attrs, write)


async def invite_external(ctx: ToolContext, args: InviteExternalArgs) -> ToolResult:
    attrs = {"event": str(args.event_id)}
    found = await event_target(ctx, args.event_id)
    if found is None or isinstance(found, str):
        return refusal(SOURCE, found or NOT_FOUND, attrs)
    event, target = found
    if not target.own or not target.sight.alone:
        return refusal(SOURCE, OWN_ONLY_ALONE if target.own else NOT_DELIVERED, attrs)
    delivery = await DeliveryRepository(ctx.session, ctx.actor.org_id).delivery(event)
    if delivery not in TOLD:
        return refusal(SOURCE, NOT_DELIVERED, attrs)
    if why := await may_go_outside(ctx, target) or await carries_draft(ctx):
        return refusal(SOURCE, why, attrs)
    ctx.owed.release = True  # always her release of exactly these addresses
    copy_out = await copy_out_for(ctx)  # a run's write only lowers it (RC19-1)

    async def write() -> ToolResult:
        actor = target.sight.writer(target.space_id, released=ctx.released)
        current = await AttendeeRepository(ctx.session, ctx.actor.org_id).of_event(event.id)
        wanted = [*map(invitee_of, current), *args.invitees()]
        written = await InvitationService(ctx.session).set_attendees(
            actor, event.id, wanted, version=args.version, run_copy_out=copy_out
        )
        text = f"Addresses added to event id={written.id} (version {written.version})."
        return ToolResult(SOURCE, text, attrs)

    return await effect(ctx, SOURCE, attrs, write)


async def _people_of(ctx: ToolContext, event: CalendarEvent, scope: Scope) -> set[uuid.UUID]:
    """The people a change reaches: the invitees of the row and its series, for a
    change of the whole or the rest of a series those of every override (content
    reaches the overrides that kept the series' value), and the organiser (who reads
    her event in full, also after leaving its space)."""
    rows = {event.id, *([event.series_id] if event.series_id else [])}
    series = () if scope is Scope.THIS else [event.series_id or event.id]
    repo = AttendeeRepository(ctx.session, ctx.actor.org_id)
    people = await repo.people_reached(rows, series)
    if event.organizer_type == PrincipalType.USER:
        people.add(event.organizer_id)
    return people


async def _addresses_of(ctx: ToolContext, event: CalendarEvent) -> list[Invitee]:
    """The event row's addresses, kept when a tool sets its people and agents."""
    rows = await AttendeeRepository(ctx.session, ctx.actor.org_id).of_event(event.id)
    return [invitee_of(row) for row in rows if row.principal_type is None]


# --- what a call changes (a release is bound to it, `approvals/gate.py`) -------------


async def calendar_subjects(
    ctx: ToolContext, args: ProposeEventArgs | CreateEventArgs
) -> list[Subject] | None:
    target = await calendar_target(ctx, args.calendar_id)
    return None if target is None else [target.subject("calendar", target.calendar_id, 0)]


async def event_subjects(
    ctx: ToolContext, args: UpdateEventArgs | InviteExternalArgs
) -> list[Subject] | None:
    found = await event_target(ctx, args.event_id)
    if found is None or isinstance(found, str):
        return None
    event, target = found
    return [_subject(target, event)]


def _subject(target: Target, event: CalendarEvent) -> Subject:
    return target.subject("event", event.id, event.version)
