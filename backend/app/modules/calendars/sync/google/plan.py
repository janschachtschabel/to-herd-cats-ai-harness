"""Which of a series' occurrences a put writes at Google (plan M10 task 14, review
R14-6): pure.

Google keeps each changed occurrence as an exception for ever. `exceptions` compares
the draft with the exceptions Google holds and plans only what differs, in order:

- each override whose occurrence Google does not already hold as that override (its
  times and content as a read takes them, `mapping.held_as`) is patched onto its
  instance (`Patch`);
- each EXDATE whose occurrence Google holds as a live exception is cancelled there
  (`Cancel`);
- each live exception the draft no longer overrides is written back to its plain
  occurrence (`mapping_out.reverted`) unless it already says what its occurrence says.

So a put that changes nothing patches no exception, and a put that went only part of
the way (`writing.put`, a fixed number of requests) plans the rest the next time.
"""

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from app.modules.calendars.ical.drafts import EventDraft, OverrideDraft
from app.modules.calendars.recurrence import Series
from app.modules.calendars.recurrence_rule import SeriesInvalid
from app.modules.calendars.sync.google.mapping import Json, cancelled, held_as, same
from app.modules.calendars.sync.google.mapping_out import instance_body, instance_of, reverted
from app.modules.calendars.sync.google.mapping_times import Unreadable

CANCEL_COST = 2  # the deletion and the read of its tombstone


@dataclass(frozen=True, slots=True)
class Patch:
    id: str
    body: dict[str, Any]


@dataclass(frozen=True, slots=True)
class Cancel:
    exception: Json


type Step = Patch | Cancel


def _plain(override: OverrideDraft, draft: EventDraft) -> bool:
    series = draft.series
    plain = Series(override.recurrence_id, series.duration, series.tzid, series.all_day)
    return override.series == plain and same(override.content, draft.content)


def _holds(
    held: Json | None, wanted: OverrideDraft, draft: EventDraft, zone: str, identity: str | None
) -> bool:
    """Whether Google holds the occurrence as `wanted` already."""
    if held is None:
        return False
    if cancelled(held):
        return False
    try:
        _, read, _ = held_as(held, draft.series, zone, draft.content, identity)
    except (Unreadable, SeriesInvalid):
        return False
    if read is None:
        return _plain(wanted, draft)
    return read.series == wanted.series and same(read.content, wanted.content)


def _says_plain(held: Json, draft: EventDraft, zone: str, identity: str | None) -> bool:
    try:
        _, read, _ = held_as(held, draft.series, zone, draft.content, identity)
    except (Unreadable, SeriesInvalid):
        return False
    return read is None


def exceptions(
    draft: EventDraft,
    master_id: str,
    held: Mapping[str, Json],
    zone: str,
    identity: str | None,
) -> list[Step]:
    """What to write of the occurrences; `held`: Google's exceptions by id."""
    if draft.series.rrule is None and not draft.series.rdates:
        return []  # a single event has none (Google drops them with the recurrence)
    steps: list[Step] = []
    named: set[str] = set()
    for override in draft.overrides:
        made = instance_of(master_id, draft.series, override.recurrence_id)
        named.add(made)
        exception = held.get(made)
        if override.content.status.value == "cancelled" and exception and cancelled(exception):
            continue
        if not _holds(exception, override, draft, zone, identity):
            steps.append(Patch(made, instance_body(override, exception, identity)))
    gone = {instance_of(master_id, draft.series, wall) for wall in draft.series.exdates}
    for event_id, exception in held.items():
        if event_id in named or cancelled(exception):
            continue
        if event_id in gone:
            steps.append(Cancel(exception))
            continue
        if _says_plain(exception, draft, zone, identity):
            continue
        body = reverted(draft, exception, identity)
        if body is not None:
            steps.append(Patch(event_id, body))
    return steps
