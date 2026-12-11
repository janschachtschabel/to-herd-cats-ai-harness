"""One's reminders of an event (plan M10 decision 8): read and set per event row.

- Reminders are a person's own: an agent has none (403 `event.reminders_people_only`).
- The event is found by the lists' rule (`sight.listed_events_sql`: its organiser, its
  attendees, the members of its space; never by admin power), as the due loop fires
  only for someone who sees it so (`reminder_firing`); any other event answers 404
  `event.not_found`, like an unknown id. A reader who sees a private event only as
  "busy" may set reminders on it: they carry ids and times only.
- Setting names the event's version read (409 `event.version_conflict`) and leaves it
  as it is; at most `MAX_PER_PERSON` distinct minutes, each 0 to `MAX_MINUTES` (422
  `event.reminders_invalid`). On a series it reaches each live override where her
  reminders were the series' (as an answer follows to overrides that held it). The
  event is locked (a series before its override) while they change, so two settings
  do not interleave and a firing finishes first (`reminder_schedule.reschedule`).
"""

import uuid
from collections.abc import Sequence

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.actor import Actor
from app.core.errors import Forbidden, ValidationFailed
from app.core.principal import PrincipalType
from app.modules.calendars import sight
from app.modules.calendars.event_change import event_not_found, lock_for_write
from app.modules.calendars.event_models import CalendarEvent
from app.modules.calendars.event_repository import EventRepository
from app.modules.calendars.event_writes import require_version
from app.modules.calendars.reminder_models import MAX_MINUTES, MAX_PER_PERSON
from app.modules.calendars.reminder_repository import ReminderRepository
from app.modules.calendars.reminder_schedule import reschedule


def check_minutes(minutes: Sequence[int]) -> list[int]:
    """`minutes` sorted, if they are a valid set of reminders (else 422)."""
    if len(minutes) > MAX_PER_PERSON or len(set(minutes)) != len(minutes):
        raise ValidationFailed("Invalid reminders", code="event.reminders_invalid")
    if any(not 0 <= m <= MAX_MINUTES for m in minutes):
        raise ValidationFailed("Invalid reminders", code="event.reminders_invalid")
    return sorted(minutes)


def _person(actor: Actor) -> uuid.UUID:
    if actor.principal.type != PrincipalType.USER:
        raise Forbidden(code="event.reminders_people_only")
    return actor.principal.id


class ReminderService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def mine(self, actor: Actor, event_id: uuid.UUID) -> list[int]:
        """The actor's reminders of the event row, by minutes."""
        person = _person(actor)
        event = await self._listed(actor, event_id)
        return await ReminderRepository(self.session, actor.org_id).minutes_of(event.id, person)

    async def set(
        self, actor: Actor, event_id: uuid.UUID, minutes: Sequence[int], *, version: int
    ) -> list[int]:
        """The actor's reminders of the event row become `minutes`; as stored."""
        person = _person(actor)
        wanted = check_minutes(minutes)
        locked = await lock_for_write(self.session, await self._listed(actor, event_id))
        event = await self._listed(actor, locked.id)  # judged on the locked row
        require_version(event, version)
        repo = ReminderRepository(self.session, actor.org_id)
        before = await repo.minutes_of(event.id, person)
        if before == wanted:
            return wanted
        changed = [event]
        if event.recurring and event.series_id is None:
            overrides = await EventRepository(self.session, actor.org_id).overrides_of(event.id)
            held = await repo.held([o.id for o in overrides], person)
            changed += [o for o in overrides if held[o.id] == before]
        for row in changed:
            await repo.replace(row.id, person, wanted)
        await reschedule(self.session, changed)
        return wanted

    async def _listed(self, actor: Actor, event_id: uuid.UUID) -> CalendarEvent:
        found = await EventRepository(self.session, actor.org_id).find(
            event_id, sight.listed_events_sql(actor), sight.attends_sql(actor)
        )
        if found is None:
            raise event_not_found()
        return found[0]
