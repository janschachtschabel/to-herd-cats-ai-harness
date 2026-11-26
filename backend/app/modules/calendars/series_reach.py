"""What a series operation does to its overrides beyond moving them (review M10 task
3b, R3b-1 and R3b-2).

- `require_full_sight`: every override an operation writes (drops, deletes, moves,
  re-homes or changes) needs the writer's full sight, as the series itself does
  (decision 3, C2): with "busy" sight of any of them the whole operation is 403
  `event.private`, saying nothing about which one; a dry run answers the same. Whether
  admin power alone showed one of them (the write is then audited).
- `spread`: a content change of a series reaches each override field whose value
  still equals the series' old value (what the override did not change itself);
  making the series private, or cancelling it, reaches every override. A value the
  series already holds reaches nothing.
"""

from collections.abc import Iterable, Mapping, Sequence
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.actor import Actor
from app.modules.calendars import sight
from app.modules.calendars.event_models import CalendarEvent, EventStatus, EventVisibility
from app.modules.calendars.event_repository import EventRepository
from app.modules.calendars.event_writes import private, raise_sequence
from app.modules.calendars.sight import Sight

# Values a series' change gives every override, whatever the override holds.
EVERYWHERE = {"visibility": EventVisibility.PRIVATE, "status": EventStatus.CANCELLED}


async def require_full_sight(
    session: AsyncSession, actor: Actor, overrides: Iterable[CalendarEvent]
) -> bool:
    """403 `event.private` unless the actor sees each override in full (on the named
    way, as a writer of their space; one it attends it sees in full); whether admin
    power alone shows any."""
    overrides = list(overrides)
    attended = await EventRepository(session, actor.org_id).attended(
        overrides, sight.attends_sql(actor)
    )
    by_power = False
    for override in overrides:
        attends = override.id in attended
        found = sight.of(actor, override, reads=True, attends=attends, named=True)
        if found is not Sight.FULL:
            raise private()
        by_power = by_power or sight.by_admin_power(
            actor, override, reads=True, attends=attends, named=True
        )
    return by_power


def spread(
    before: Mapping[str, Any], content: Mapping[str, Any], overrides: Sequence[CalendarEvent]
) -> list[tuple[CalendarEvent, dict[str, Any]]]:
    """For each override the content change reaches, the values it takes: `before`
    holds the series' content before the change, `content` what the change names."""
    reached = []
    for override in overrides:
        values = {
            name: new
            for name, new in content.items()
            if before[name] != new  # the series' value changes
            and getattr(override, name) != new
            and (getattr(override, name) == before[name] or EVERYWHERE.get(name) == new)
        }
        if values:
            reached.append((override, values))
    return reached


def apply(reached: Sequence[tuple[CalendarEvent, Mapping[str, Any]]]) -> None:
    for override, values in reached:
        for name, value in values.items():
            setattr(override, name, value)
        raise_sequence(override, values)
        override.version += 1
