"""`find_free_time` (plan M10 decision 20, task 18): free slots for a meeting and each
person's busy times, never a title, a place, an id of an event, a calendar or a space.

- It asks as the free-slot search does (`calendars/slot_search.py`: `directory.read`,
  at most 50 people and 62 days), with the run's actor, whose principal is the asking
  person, and counts as a run (`run=True`): every agent she asks counts together
  under her runs' own key (`freebusy.RUN_LIMIT`, 30 in 10 minutes), apart from her
  own 60. The count goes into the step's transaction (`RateLimiter.admit`): the step
  commits it with its journal entry.
- Busy times are no content (decision 4): the AI policy rules content, not busy times,
  so a person whose calendars lie in a space with policy `none` is still busy (else
  she would seem free). Errors name a code, never anything of an event.
- Only where no guest reads along (`scope.guest_reads_along`): availability is the
  directory's, which guests do not have.
- It needs a run (its place), so `/mcp` does not offer it (decision 21).
"""

import uuid
from datetime import timedelta
from typing import Annotated, Self

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, model_validator

from app.core.errors import AppError
from app.modules.agents.scope import guest_reads_along, place_of
from app.modules.agents.toolbox.base import ToolContext
from app.modules.agents.toolbox.calendar_reading import MAX_SPAN, SOURCE, Zone, when
from app.modules.calendars.intervals import Interval
from app.modules.calendars.slot_search import SlotQuery, find_slots
from app.runtime.loop import ToolResult

MAX_PEOPLE = 20
GUESTS = "find_free_time is not available here: a guest reads along."


class FindFreeTimeArgs(BaseModel):
    model_config = ConfigDict(extra="forbid")

    people: list[uuid.UUID] = Field(default_factory=list, max_length=MAX_PEOPLE)
    with_me: bool = True
    start: AwareDatetime
    end: AwareDatetime
    duration_minutes: Annotated[int, Field(ge=5, le=24 * 60)]
    time_zone: Zone | None = None
    slots: Annotated[int, Field(ge=1, le=20)] = 5

    @model_validator(mode="after")
    def _checked(self) -> Self:
        if not timedelta(0) < self.end - self.start <= MAX_SPAN:
            raise ValueError("end after start, at most 62 days")
        if not self.people and not self.with_me:
            raise ValueError("name at least one person")
        return self


async def find_free_time(ctx: ToolContext, args: FindFreeTimeArgs) -> ToolResult:
    run = ctx.run
    place = await place_of(ctx.session, run.org_id, run.conversation_id, run.user_id)
    if place is None or await guest_reads_along(ctx.session, run.org_id, place):
        return ToolResult(SOURCE, GUESTS, failed=True)
    me = ctx.actor.principal.id
    people = list(dict.fromkeys([*([me] if args.with_me else []), *args.people]))
    query = SlotQuery(
        people=people,
        start=args.start,
        end=args.end,
        duration=timedelta(minutes=args.duration_minutes),
        zone=args.time_zone,
        limit=args.slots,
    )
    try:
        found = await find_slots(ctx.session, ctx.actor, query, run=True)
    except AppError as error:  # a code only
        return ToolResult(SOURCE, f"Refused: {error.code}", failed=True)
    zone = found.zone
    lines = [f"(times in {zone}; working hours Monday to Friday, 9 to 17)", "free slots:"]
    lines += [f"- {when(s.start, s.end, False, zone)}" for s in found.slots] or ["- none"]
    if found.cursor:
        lines.append("(more slots after the last one: ask again from its end)")
    for person in people:
        who = "you (the person who asked)" if person == me else f"person id={person}"
        if person in found.not_considered:
            lines.append(f"{who}: too many events to compute, not considered")
        elif person not in found.busy:
            lines.append(f"{who}: unknown, left out")
        else:
            lines.append(f"{who}: busy {_spans(found.busy[person], zone)}")
    return ToolResult(SOURCE, "\n".join(lines))


def _spans(spans: list[Interval], zone: str) -> str:
    return ", ".join(when(s.start, s.end, False, zone) for s in spans) or "never"
