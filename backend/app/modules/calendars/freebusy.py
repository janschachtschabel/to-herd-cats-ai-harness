"""Free/busy (plan M10 task 5, decision 4): availability is no content.

`busy(session, actor, people, start, end)` → per person, her busy times in
`[start, end)`, merged, sorted and rounded outward to 5 minutes (`intervals.rounded`),
never an id, a title, a calendar or a space. The window is widened to the 5-minute grid
before anything is loaded and the rounded answer cut back to it, so any window answers
the day's answer cut to it (a narrow one does not tell an event's minute).

- Whose events: those in her personal space's calendars, those she organises, and
  those she is invited to and did not decline (unanswered and tentative answers
  count); a team event makes only its attendees and organiser busy. Only `busy`
  events, never cancelled ones; tentative events count; a private event counts like
  any other (its times only). Overrides count at their own time and with their own
  attendees, deleted occurrences not at all (`busy_spans.py`).
- Dense calendars: the expansion's work bounds the query (beyond it 422
  `calendar.window_too_dense`, counted); its occurrence cap (2,000) bounds each person
  alone: a person whose own calendar holds more in the window is named in
  `not_computable` and has no busy list, and nobody else's answer changes.
- All-day events are busy from the start to the end of their days in the person's own
  time zone (`app_user.time_zone`, decision 9; UTC without one).
- The event being changed (`except_event`, and one occurrence of a series with
  `except_occurrence`; review M10 task 12a R12a-2, RC12a-1) is left out only where
  the asker sees it in full; anything else is ignored without a word
  (`freebusy_except.py`, `tests/test_private_path_freebusy.py`).
- Agents are always free (an empty list); an id that is no active person and no agent
  the directory shows the asker is left out of the answer.
- Who asks: whoever holds `directory.read` (everyone but guests; 403), for at most 50
  people (`calendar.too_many_people`, none: `calendar.no_people`) and 62 days
  (`calendar.window_too_long`) in the years 1900 to 2399; at most 60 queries in 10
  minutes per asker (`LIMIT`, PostgreSQL's rate limiter, judged at the wall time,
  `LIMIT_CLOCK`; 429 `calendar.freebusy_limited` with `Retry-After`, counted). The
  free-slot search (`slot_search.py`) asks through the same checks and count. The
  runs of her agents (`find_free_time`) count apart, under a key of their own for
  her (`RUN_LIMIT` in the same 10 minutes, review M10 task 18 R18-6): they never spend
  her own 60, nor make her own queries wait on a run step's lock of the key.
"""

import uuid
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.access import Action, Actor, can, require
from app.core.clock import Clock, WallClock
from app.core.errors import RateLimited, ValidationFailed
from app.core.ratelimit import LONG, RateLimiter
from app.modules.calendars.busy_spans import spans_of
from app.modules.calendars.freebusy_except import excepted
from app.modules.calendars.freebusy_repository import FreeBusyRepository
from app.modules.calendars.intervals import (
    Interval,
    ceil_step,
    clipped,
    floor_step,
    merged,
    rounded,
)
from app.modules.calendars.metrics import FREEBUSY_LIMITED
from app.modules.calendars.window import FIRST_WALL, LAST_WALL

MAX_PEOPLE = 50
MAX_SPAN = timedelta(days=62)
LIMIT = 60
RUN_LIMIT = 30  # her agents' runs together, under their own key
LIMIT_WINDOW = timedelta(minutes=10)
LIMITED = "calendar.freebusy_limited"
# The time the query limit counts by: the wall time, like every rate limit (tests set
# a `SettableClock`).
LIMIT_CLOCK: Clock = WallClock()


@dataclass(frozen=True, slots=True)
class Availability:
    """Per person or agent found, in the order asked, her busy times; `not_computable`,
    the people whose own calendar holds more than `expansion.MAX_OCCURRENCES`
    occurrences in the window (ids only, in the order asked)."""

    busy: dict[uuid.UUID, list[Interval]]
    not_computable: list[uuid.UUID]


async def busy(
    session: AsyncSession,
    actor: Actor,
    people: Sequence[uuid.UUID],
    start: datetime,
    end: datetime,
    *,
    except_event: uuid.UUID | None = None,
    except_occurrence: datetime | None = None,
) -> Availability:
    """See the module's docstring."""
    asked = await admit(session, actor, people, start, end)
    return await busy_of(
        session,
        actor,
        asked,
        start,
        end,
        except_event=except_event,
        except_occurrence=except_occurrence,
    )


async def admit(
    session: AsyncSession,
    actor: Actor,
    people: Sequence[uuid.UUID],
    start: datetime,
    end: datetime,
) -> list[uuid.UUID]:
    """The right, the bounds and the query limit, in that order (a refused query does
    not count); the ids asked for, each once, in order."""
    await require(session, actor, Action.DIRECTORY_READ)
    asked = checked(people, start, end)
    await count(session, actor)
    return asked


def checked(people: Sequence[uuid.UUID], start: datetime, end: datetime) -> list[uuid.UUID]:
    """The bounds of a query; the ids asked for, each once, in order."""
    asked = list(dict.fromkeys(people))
    if not asked:
        raise ValidationFailed(code="calendar.no_people")
    if len(asked) > MAX_PEOPLE:
        raise ValidationFailed(code="calendar.too_many_people")
    if not (_in_years(start) and _in_years(end)):
        raise ValidationFailed(code="calendar.window_out_of_range")
    if end <= start:
        raise ValidationFailed(code="calendar.invalid_window")
    if end - start > MAX_SPAN:
        raise ValidationFailed(code="calendar.window_too_long")
    return asked


async def count(session: AsyncSession, actor: Actor, *, run: bool = False) -> None:
    """One query of the asker, else 429. A request's count commits at once (a refused
    query is what is counted), key `long:freebusy:<principal>`, `LIMIT`. A run's step
    (`run`: an agent's `find_free_time`, plan M10 task 18) counts inside its own
    transaction (`RateLimiter.admit`), which commits the hit with the step's journal
    entry, under `long:freebusy-agent:<principal>` and `RUN_LIMIT`: the principal is
    the person who asked (a run acts as her), so every agent she asks counts together
    (an agent cannot multiply the limit), apart from her own queries, which neither
    lose their share to her runs nor wait on a step's lock of the key."""
    limit, name = (RUN_LIMIT, "freebusy-agent") if run else (LIMIT, "freebusy")
    limiter = RateLimiter(session, limit=limit, window=LIMIT_WINDOW)
    key = f"{LONG}{name}:{actor.principal}"
    now = LIMIT_CLOCK.now()
    take = limiter.admit if run else limiter.acquire
    if await take(key, now) is not None:
        return
    FREEBUSY_LIMITED.inc()
    refused = RateLimited(code=LIMITED)
    refused.retry_after = await limiter.retry_after(key, now)
    raise refused


async def busy_of(
    session: AsyncSession,
    actor: Actor,
    asked: Sequence[uuid.UUID],
    start: datetime,
    end: datetime,
    *,
    except_event: uuid.UUID | None = None,
    except_occurrence: datetime | None = None,
) -> Availability:
    """The busy times of the people and agents among `asked` the asker may find, after
    `admit`; what `except_event` and `except_occurrence` leave out
    (`freebusy_except.py`)."""
    repo = FreeBusyRepository(session, actor.org_id)
    left_out = await excepted(repo, actor, except_event, except_occurrence)
    persons = await repo.zones_of(asked)
    rest = [i for i in asked if i not in persons]
    agents = set()
    if rest and await can(session, actor, Action.AI_USE):
        agents = await repo.agents(rest, viewer=actor.principal.id)
    # Rows are loaded and expanded for the window widened to the grid, then rounded and
    # merged, and only then cut to it: the answer for any window is the day's answer cut
    # to it, so a narrow window tells no more than the rounded one (review R5-1).
    spans = await spans_of(
        session, repo, persons, floor_step(start), ceil_step(end), left_out=left_out
    )
    return Availability(
        busy={
            i: clipped(merged(rounded(s) for s in spans.found.get(i, ())), start, end)
            for i in asked
            if i in spans.found or i in agents
        },
        not_computable=[i for i in asked if i in spans.dense],
    )


def _in_years(bound: datetime) -> bool:
    return FIRST_WALL <= bound.replace(tzinfo=None) <= LAST_WALL
