"""What a free/busy question leaves out while an event is being changed (review M10
task 12a R12a-2, re-check RC12a-1): `except_event`, and with it `except_occurrence`.

- `except_event` alone: the named row and, for a series, its overrides, each only
  when the asker sees it in full by the lists' rule (`sight.listed_events_sql` ∧
  `sight.full_sql(named=False)`: organiser, attendee, or a reader of its space when it
  is not private; never by admin power, never audited).
- With `except_occurrence` (the series' wall time in its zone, ISO without offset, as
  `occurrence` of `PATCH /api/events/{id}`): only when `except_event` names a series
  the asker sees in full; the series stays busy except that one occurrence (it goes
  into the expansion's `taken` set, as an override's would, under the same `Budget`),
  and an override standing for it that she sees in full is left out too.
- Anything else (an id she does not see in full, an occurrence beside a row that is
  no series) is ignored without a word: the answer is the one without it, so naming
  an id tells nothing. A malformed occurrence is refused by the schema (422) before
  anything is looked up, whoever asks.
"""

import uuid
from dataclasses import dataclass, field
from datetime import datetime

from sqlalchemy import and_

from app.core.actor import Actor
from app.modules.calendars import sight
from app.modules.calendars.expansion import Taken
from app.modules.calendars.freebusy_repository import FreeBusyRepository


@dataclass(frozen=True, slots=True)
class Excepted:
    """Rows left out of the busy rows; (series, occurrence) pairs dropped from them."""

    rows: frozenset[uuid.UUID] = frozenset()
    occurrences: Taken = field(default_factory=set)


async def excepted(
    repo: FreeBusyRepository,
    actor: Actor,
    event_id: uuid.UUID | None,
    occurrence: datetime | None,
) -> Excepted:
    """See the module's docstring."""
    if event_id is None:
        return Excepted()
    full = and_(sight.listed_events_sql(actor), sight.full_sql(actor, named=False))
    rows = await repo.rows_of(event_id, full)
    if occurrence is None:
        return Excepted(rows=frozenset(row.id for row in rows))
    named = next((row for row in rows if row.id == event_id), None)
    if named is None or named.series_id is not None or not named.series:
        return Excepted()
    standing = {row.id for row in rows if row.recurrence_id == occurrence}
    return Excepted(rows=frozenset(standing), occurrences={(event_id, occurrence)})
