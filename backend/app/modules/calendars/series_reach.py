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
  series already holds reaches nothing. Fail-closed (review M10a-A-3): an override
  that is private or cancelled keeps it, so making the series public or confirming it
  again reaches none of those. No answer depends on content the writer cannot see
  (M10a-A-4): an override she does not see in full (`full_sight`) takes only the
  values that reach every override (private, cancelled); every other content field
  passes over it (it keeps its own), so it is never written, and never refused, for
  a value it may hold. Times and rules reach it as before (`series_rebase`): busy
  sight shows them.
"""

import uuid
from collections.abc import Collection, Iterable, Mapping, Sequence
from dataclasses import dataclass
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


@dataclass(frozen=True, slots=True)
class FullSight:
    """Of some overrides, the ids the actor sees in full; whether admin power alone
    shows any of those."""

    ids: frozenset[uuid.UUID]
    by_power: bool


async def full_sight(
    session: AsyncSession, actor: Actor, overrides: Iterable[CalendarEvent]
) -> FullSight:
    """Which of the overrides the actor sees in full (on the named way, as a writer of
    their space; one it attends it sees in full)."""
    overrides = list(overrides)
    if not overrides:
        return FullSight(frozenset(), False)
    attended = await EventRepository(session, actor.org_id).attended(
        overrides, sight.attends_sql(actor)
    )
    ids, by_power = set(), False
    for override in overrides:
        attends = override.id in attended
        if sight.of(actor, override, reads=True, attends=attends, named=True) is Sight.FULL:
            ids.add(override.id)
            by_power = by_power or sight.by_admin_power(
                actor, override, reads=True, attends=attends, named=True
            )
    return FullSight(frozenset(ids), by_power)


async def require_full_sight(
    session: AsyncSession, actor: Actor, overrides: Iterable[CalendarEvent]
) -> bool:
    """403 `event.private` unless the actor sees each override in full; whether admin
    power alone shows any."""
    overrides = list(overrides)
    seen = await full_sight(session, actor, overrides)
    if any(override.id not in seen.ids for override in overrides):
        raise private()
    return seen.by_power


async def spreading(
    session: AsyncSession,
    actor: Actor,
    before: Mapping[str, Any],
    content: Mapping[str, Any],
    overrides: Sequence[CalendarEvent],
) -> list[tuple[CalendarEvent, dict[str, Any]]]:
    """`spread` with the overrides the actor sees in full read first (only when there
    is content to spread)."""
    if not content or not overrides:
        return []
    seen = await full_sight(session, actor, overrides)
    return spread(before, content, overrides, full=seen.ids)


def spread(
    before: Mapping[str, Any],
    content: Mapping[str, Any],
    overrides: Sequence[CalendarEvent],
    *,
    full: Collection[uuid.UUID],
) -> list[tuple[CalendarEvent, dict[str, Any]]]:
    """For each override the content change reaches, the values it takes: `before`
    holds the series' content before the change, `content` what the change names,
    `full` the overrides the writer sees in full."""
    reached = []
    for override in overrides:
        values = {
            name: new
            for name, new in content.items()
            if before[name] != new  # the series' value changes
            and getattr(override, name) != new
            and _reaches(override, name, new, before[name], seen=override.id in full)
        }
        if values:
            reached.append((override, values))
    return reached


def _reaches(override: CalendarEvent, name: str, new: Any, old: Any, *, seen: bool) -> bool:
    """Whether the series' new value of the field `name` reaches the override."""
    protective = EVERYWHERE.get(name)
    if new == protective:
        return True
    if protective is not None and getattr(override, name) == protective:
        return False  # private or cancelled stays so (fail-closed)
    return seen and getattr(override, name) == old


def apply(reached: Sequence[tuple[CalendarEvent, Mapping[str, Any]]]) -> None:
    for override, values in reached:
        for name, value in values.items():
            setattr(override, name, value)
        raise_sequence(override, values)
        override.version += 1
