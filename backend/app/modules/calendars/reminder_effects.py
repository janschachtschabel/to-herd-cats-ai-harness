"""What writes of events and answers do to reminders (plan M10 decision 8).

- Every write of an event that may place occurrences anew (`Announced.places`: a new
  or deleted row, or a change of times, rule, dates or status; not a title or the
  attendees) reckons the reminders of the rows it wrote anew (`reckon` on
  `event_writes.ON_ANNOUNCE`: the row announced, the overrides it names, and for an
  override its series, whose occurrences the override took).
- A new override starts with a copy of its series' reminders, the part a split makes
  takes them along (`copy_reminders` on `series.ON_OVERRIDE` and `series_split.CARRY`).
- Defaults: a new event that is not all-day reminds its organiser (a person)
  `DEFAULT_MINUTES` before (`on_created`), and whoever accepts an invitation to such
  an event and has no reminders of it gets the same (`after_response`); declining
  removes one's reminders of the row (and of the overrides the answer reached).

The hooks are registered when this module is imported (`events.py`, the one way into
every change of an event, imports it).
"""

from collections.abc import Sequence

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.actor import Actor
from app.core.principal import PrincipalType
from app.modules.calendars import event_writes, series, series_split
from app.modules.calendars.attendee_models import Response
from app.modules.calendars.event_models import CalendarEvent
from app.modules.calendars.event_repository import EventRepository
from app.modules.calendars.event_writes import Announced
from app.modules.calendars.reminder_models import DEFAULT_MINUTES
from app.modules.calendars.reminder_repository import ReminderRepository
from app.modules.calendars.reminder_schedule import reschedule


async def reckon(
    session: AsyncSession,
    event: CalendarEvent,
    overrides: Sequence[CalendarEvent],
    announced: Announced,
) -> None:
    """`event_writes.ON_ANNOUNCE`: the reminders of every row the write touched, if it
    may have placed occurrences anew (review M10 task 6, R6-6)."""
    if not announced.places:
        return
    touched = [event, *overrides]
    if event.series_id is not None:
        master = await session.get(CalendarEvent, event.series_id)
        touched += [master] if master is not None else []
    await reschedule(session, touched)


async def copy_reminders(
    session: AsyncSession, source: CalendarEvent, target: CalendarEvent
) -> None:
    """`series.ON_OVERRIDE` and `series_split.CARRY`: `source`'s reminders onto the new
    row `target` (reckoned when the write announces it)."""
    await ReminderRepository(session, source.org_id).copy(source.id, target.id)


async def on_created(session: AsyncSession, event: CalendarEvent) -> None:
    """The organiser's default reminder of a new event (none all-day, none for an
    agent); reckoned when the creation is announced."""
    if event.all_day or event.organizer_type != PrincipalType.USER:
        return
    repo = ReminderRepository(session, event.org_id)
    await repo.replace(event.id, event.organizer_id, [DEFAULT_MINUTES])


async def after_response(
    session: AsyncSession, actor: Actor, event: CalendarEvent, response: Response
) -> None:
    """After the actor's answer to the event row (followed to some overrides): on
    every row now holding it, declined removes her reminders, accepted gives her the
    default where she has none (not all-day). Only a person has reminders (an
    agent's answer changes none: review M10 task 6, R6-7)."""
    if response not in (Response.DECLINED, Response.ACCEPTED):
        return
    if actor.principal.type != PrincipalType.USER:
        return
    person = actor.principal.id
    rows = [event]
    if event.recurring and event.series_id is None:
        rows += await EventRepository(session, event.org_id).overrides_of(event.id)
    repo = ReminderRepository(session, event.org_id)
    holding = set(await repo.answered([r.id for r in rows], person, response))
    rows = [r for r in rows if r.id in holding]
    if response == Response.DECLINED:
        await repo.remove([r.id for r in rows], person)
        return
    held = await repo.held([r.id for r in rows], person)
    rows = [r for r in rows if not r.all_day and not held[r.id]]
    for row in rows:
        await repo.replace(row.id, person, [DEFAULT_MINUTES])
    await reschedule(session, rows)


def _register() -> None:
    for hooks in (series.ON_OVERRIDE, series_split.CARRY):
        if copy_reminders not in hooks:
            hooks.append(copy_reminders)
    if reckon not in event_writes.ON_ANNOUNCE:
        event_writes.ON_ANNOUNCE.append(reckon)


_register()
