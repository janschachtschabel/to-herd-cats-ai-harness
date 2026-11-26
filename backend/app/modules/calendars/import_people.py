"""Who an imported event names (plan M10 task 7b, decisions 7 and 10).

- `ATTENDEE` lines become addresses (`email`, display name, role, answer as the file
  says): nothing sends them an invitation (`delivery` `not_sent`), and no person of
  the system is told, even one whose address it is (an address row is never a
  principal; decision 7). They replace the row's stored addresses; the people and
  agents invited in the system stay. Beyond the row's 100 attendees, or longer than a
  stored address may be, an address is `ical.attendee_dropped`.
- `VALARM`s become the importing person's reminders of each row (an agent has none),
  replacing hers; an event without a VALARM leaves her reminders of it as they are
  (an outside file rarely carries alarms; the caller does not call `set_reminders`).
"""

from collections import Counter
from collections.abc import Sequence

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.actor import Actor
from app.core.principal import PrincipalType
from app.modules.calendars.attendee_models import (
    EMAIL_MAX,
    MAX_ATTENDEES,
    NAME_MAX,
    AttendeeRole,
    CalendarEventAttendee,
    Response,
    fold_address,
)
from app.modules.calendars.attendee_repository import AddressTaken, AttendeeRepository
from app.modules.calendars.event_models import CalendarEvent
from app.modules.calendars.ical import problems
from app.modules.calendars.ical.drafts import AttendeeDraft
from app.modules.calendars.ical.problems import Skip
from app.modules.calendars.reminder_repository import ReminderRepository
from app.modules.calendars.reminders import check_minutes


async def set_addresses(
    session: AsyncSession,
    row: CalendarEvent,
    attendees: Sequence[AttendeeDraft],
    notes: Counter[str],
) -> bool:
    """The row's addresses become `attendees`; whether anything changed."""
    repo = AttendeeRepository(session, row.org_id)
    current = await repo.of_event(row.id)
    stored = {fold_address(a.email or ""): a for a in current if a.principal_type is None}
    room = MAX_ATTENDEES - (len(current) - len(stored))
    wanted: dict[str, AttendeeDraft] = {}
    for attendee in attendees:
        if len(attendee.email) > EMAIL_MAX or len(wanted) >= room:
            notes[problems.ATTENDEE_DROPPED] += 1
            continue
        wanted.setdefault(fold_address(attendee.email), attendee)
    gone = [a for key, a in stored.items() if key not in wanted]
    added: list[CalendarEventAttendee] = []
    changed = bool(gone)
    for key, attendee in wanted.items():
        values = (
            (attendee.name or "")[:NAME_MAX],
            AttendeeRole(attendee.role.value),
            Response(attendee.response.value),
        )
        row_of = stored.get(key)
        if row_of is None:
            added.append(
                CalendarEventAttendee(
                    org_id=row.org_id,
                    event_id=row.id,
                    email=attendee.email,
                    name=values[0],
                    role=values[1],
                    response=values[2],
                )
            )
        elif (row_of.name, row_of.role, row_of.response) != values:
            row_of.name, row_of.role, row_of.response = values
            changed = True
    await repo.remove(gone)
    try:
        await repo.add(added)
    except AddressTaken:  # as the database folds them: the event is skipped (R7b-7)
        raise Skip(problems.EVENT_REJECTED) from None
    return changed or bool(added)


async def set_reminders(
    session: AsyncSession, actor: Actor, rows: Sequence[CalendarEvent], alarms: Sequence[int]
) -> bool:
    """The importing person's reminders of each row become the file's alarms; whether
    any changed (reckoned when the rows are announced, or by the caller)."""
    if actor.principal.type != PrincipalType.USER:
        return False
    wanted = check_minutes(alarms)
    repo = ReminderRepository(session, actor.org_id)
    held = await repo.held([row.id for row in rows], actor.principal.id)
    changed = False
    for row in rows:
        if held[row.id] != wanted:
            await repo.replace(row.id, actor.principal.id, wanted)
            changed = True
    await session.flush()
    return changed
