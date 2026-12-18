"""Reading an iCalendar file into event drafts (plan M10 decision 10): lenient, and
whatever it leaves out is counted by code (`problems`), never raised.

The VEVENTs of every VCALENDAR in the data are grouped by UID in the order of their
first appearance: the one without RECURRENCE-ID is the series, the others replace one
of its occurrences each (an override with `STATUS:CANCELLED` deletes it instead, as an
EXDATE). A group without its series is one `InstanceDraft` per occurrence
(`reading_instances`, R7b-1). Up to `limit` events are read; every group after that counts as
`ical.over_limit` without being parsed. Times: `times`; zones: `zones`; texts,
attendees and alarms: `content`.

`Parsed.left_out` names the UID of every group read from the file but left out whole
(skipped by any code, over the limit or the budget); `Parsed.uid_unknown` says that
some event may have been left out whose UID is not known (no calendar, an event
without a readable UID). A subscription's mirror keeps the
stored rows of `left_out` and deletes nothing while `uid_unknown` (review M10 task 8b,
R8b-2).
"""

from collections import Counter
from dataclasses import dataclass, field, replace
from datetime import datetime

from app.modules.calendars import zones
from app.modules.calendars.ical import content, lines, problems, times
from app.modules.calendars.ical.budget import Budget, OverBudget
from app.modules.calendars.ical.drafts import (
    MAX_OVERRIDES,
    MAX_UID,
    EventDraft,
    InstanceDraft,
    OverrideDraft,
    Status,
)
from app.modules.calendars.ical.frame import Frame
from app.modules.calendars.ical.problems import Skip
from app.modules.calendars.ical.reading_instances import instances
from app.modules.calendars.ical.reading_series import occurrences, read_series
from app.modules.calendars.ical.zones import Resolver
from app.modules.calendars.recurrence import Series

# Codes after which an event may be missing whose UID is not known.
# A broken content line is counted in a group whose UID is known (a broken UID line
# is `ical.uid_missing` already), so it is not one of them (re-check M10 8b, RC8b-4).
UID_UNKNOWN = frozenset({problems.UNREADABLE, problems.UID_MISSING})


@dataclass(frozen=True, slots=True)
class Parsed:
    events: list[EventDraft | InstanceDraft]
    problems: Counter[str]
    left_out: frozenset[str] = frozenset()

    @property
    def uid_unknown(self) -> bool:
        return not UID_UNKNOWN.isdisjoint(self.problems)


@dataclass(slots=True)
class _Group:
    master: lines.Component | None = None
    overrides: list[lines.Component] = field(default_factory=list)

    def parts(self) -> list[lines.Component]:
        return ([self.master] if self.master else []) + self.overrides


def parse(data: bytes, *, default_zone: str, limit: int, budget: Budget | None = None) -> Parsed:
    """The events of `data`, read in the calendar's zone `default_zone` (for floating
    times; an unknown zone is the caller's error: `zones.ZoneUnknown`). `budget`: the
    work it may spend, shared with the caller's other parses (a CalDAV page); a fresh
    `WORK_LIMIT` when None."""
    zones.zone(default_zone)
    try:
        tops, found = lines.read(data)
    except (ValueError, ArithmeticError, LookupError, RecursionError):  # the last guard
        return Parsed([], Counter({problems.UNREADABLE: 1}))
    if not any(top.name == "VCALENDAR" for top in tops):
        return Parsed([], Counter({problems.UNREADABLE: 1}))
    timezones: dict[str, lines.Component] = {}
    events: list[lines.Component] = []
    # the components of every VCALENDAR, and those found beside one (after an early
    # END:VCALENDAR, R7a-8)
    children = [c for top in tops for c in (top.children if top.name == "VCALENDAR" else [top])]
    for child in children:
        if child.name == "VEVENT":
            events.append(child)
        elif child.name == "VTIMEZONE":
            tzid = child.first("TZID")
            if tzid is not None:  # TEXT: some write it escaped (`\,`), some not
                timezones.setdefault(tzid.text.strip(), child)
                timezones.setdefault(tzid.raw.strip(), child)
        else:
            found[problems.NOT_AN_EVENT] += 1
    resolver = Resolver(timezones)
    budget = Budget() if budget is None else budget
    drafts: list[EventDraft | InstanceDraft] = []
    left_out: set[str] = set()
    for uid, group in _groups(events, found).items():
        if len(drafts) >= limit:
            found[problems.OVER_LIMIT] += 1
            left_out.add(uid)
            continue
        if budget.exhausted:
            found[problems.OVER_BUDGET] += 1
            left_out.add(uid)
            continue
        notes: Counter[str] = Counter()
        try:
            frame = Frame.of(default_zone, resolver, group.parts(), budget)
            if group.master is None:  # occurrences without their series (R7b-1)
                alone = instances(uid, group.overrides, frame, notes)
                if not alone:  # every occurrence skipped: left out whole (RC8b-2)
                    left_out.add(uid)
                room = limit - len(drafts)
                drafts.extend(alone[:room])
                notes[problems.OVER_LIMIT] += max(len(alone) - room, 0)
            else:
                drafts.append(_draft(uid, group, frame, notes))
            found.update(notes)
        except Skip as skip:
            found[skip.code] += 1
            left_out.add(uid)
        except (ValueError, ArithmeticError, LookupError, RecursionError):
            found[problems.EVENT_UNREADABLE] += 1  # the last guard: never raise for a file
            left_out.add(uid)
        found[problems.LINE_UNREADABLE] += sum(_broken(part) for part in group.parts())
    return Parsed(drafts, +found, frozenset(left_out))


def _groups(events: list[lines.Component], found: Counter[str]) -> dict[str, _Group]:
    groups: dict[str, _Group] = {}
    for event in events:
        written = event.quick("UID")
        uid = lines.one_word(written.text) if written else ""
        if not uid or len(uid) > MAX_UID:
            found[problems.UID_MISSING] += 1
            continue
        group = groups.setdefault(uid, _Group())
        if event.quick("RECURRENCE-ID") is not None:
            group.overrides.append(event)
        elif group.master is None:
            group.master = event
        else:
            found[problems.DUPLICATE_UID] += 1
    return groups


def _broken(part: lines.Component) -> int:
    count, todo = 0, [part]
    while todo:
        each = todo.pop()
        count += each.broken
        todo.extend(each.children)
    return count


def _draft(uid: str, group: _Group, frame: Frame, notes: Counter[str]) -> EventDraft:
    master = group.master
    assert master is not None  # orphaned overrides are counted by `parse`
    begin, series = read_series(master, frame, notes, single=False)
    parts = group.overrides[:MAX_OVERRIDES]
    notes[problems.OVER_LIMIT] += len(group.overrides) - len(parts)
    ids = _recurrence_ids(parts, begin, series, frame, notes)
    overrides: dict[datetime, OverrideDraft] = {}
    cancelled: set[datetime] = set()
    for part, recurrence_id in zip(parts, ids, strict=True):
        if recurrence_id is None:
            continue
        try:
            override = _override(part, recurrence_id, frame, notes)
        except OverBudget:
            raise
        except Skip as skip:
            notes[skip.code] += 1
            continue
        if recurrence_id in overrides or recurrence_id in cancelled:
            notes[problems.DUPLICATE_UID] += 1
        elif override is None:
            cancelled.add(recurrence_id)
        else:
            overrides[recurrence_id] = override
    exdates = (set(series.exdates) | cancelled) - set(overrides)
    series = replace(series, exdates=tuple(sorted(exdates)))
    return EventDraft(
        uid=uid,
        series=series,
        content=content.read(master, all_day=series.all_day, notes=notes),
        organiser=content.organiser(master),
        overrides=tuple(overrides[key] for key in sorted(overrides)),
        alarms=content.alarms(master, series.duration, notes),
        utc_start=begin.utc_start,
    )


def _recurrence_ids(
    parts: list[lines.Component],
    begin: times.Start,
    series: Series,
    frame: Frame,
    notes: Counter[str],
) -> list[datetime | None]:
    """Each override's recurrence id as the series names it, or None (counted): the
    series is expanded once for all of them (R7a-4)."""
    values: list[tuple[datetime, datetime | None] | None] = []
    for part in parts:
        written = part.first("RECURRENCE-ID")
        try:
            if written is None:
                raise Skip(problems.TIME_INVALID)
            if (written.param("RANGE") or "").upper() == "THISANDFUTURE":
                raise Skip(problems.OVERRIDE_UNSUPPORTED)
            found = times.moments(written, begin, frame)
            if not found:
                raise Skip(problems.TIME_INVALID)
            values.append(found[0])
        except OverBudget:
            raise
        except Skip as skip:
            notes[skip.code] += 1
            values.append(None)
    named = occurrences(series, [v for v in values if v is not None], frame)
    ids: list[datetime | None] = []
    for value in values:
        if value is not None and value not in named:
            notes[problems.OVERRIDE_UNMATCHED] += 1
        ids.append(named.get(value) if value is not None else None)
    return ids


def _override(
    part: lines.Component, recurrence_id: datetime, frame: Frame, notes: Counter[str]
) -> OverrideDraft | None:
    if content.status(part) is Status.CANCELLED:
        return None
    begin, own = read_series(part, frame, notes, single=True)
    read = content.read(part, all_day=own.all_day, notes=notes)
    return OverrideDraft(recurrence_id, own, read, utc_start=begin.utc_start)
