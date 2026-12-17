"""Occurrences without their series in the file (review M10 task 7b, R7b-1): a
detached instance (RFC 5545 3.8.4.4), as a person is sent one occurrence (RFC 4791
4.1) or an override is exported alone. Each becomes an `InstanceDraft` naming its
occurrence as written (`InstanceDraft.named`); the import maps it onto the series its
UID names in the calendar, or counts it `ical.override_orphaned` when there is none.

Per UID at most `MAX_OVERRIDES` (the rest `ical.over_limit`); a second one naming the
same occurrence is `ical.duplicate_uid`; `RANGE=THISANDFUTURE` is
`ical.override_unsupported`.
"""

from collections import Counter
from datetime import UTC, date, datetime

from app.modules.calendars import zones
from app.modules.calendars.ical import content, lines, problems
from app.modules.calendars.ical.budget import OverBudget
from app.modules.calendars.ical.drafts import MAX_OVERRIDES, InstanceDraft
from app.modules.calendars.ical.frame import Frame
from app.modules.calendars.ical.problems import Skip
from app.modules.calendars.ical.reading_series import read_series


def instances(
    uid: str, parts: list[lines.Component], frame: Frame, notes: Counter[str]
) -> list[InstanceDraft]:
    kept = parts[:MAX_OVERRIDES]
    notes[problems.OVER_LIMIT] += len(parts) - len(kept)
    named: set[date | datetime] = set()
    found: list[InstanceDraft] = []
    for part in kept:
        try:
            draft = _instance(uid, part, frame, notes)
        except OverBudget:
            raise
        except Skip as skip:
            notes[skip.code] += 1
            continue
        if draft.named in named:
            notes[problems.DUPLICATE_UID] += 1
            continue
        named.add(draft.named)
        found.append(draft)
    return found


def _instance(uid: str, part: lines.Component, frame: Frame, notes: Counter[str]) -> InstanceDraft:
    written = part.first("RECURRENCE-ID")
    if written is None:
        raise Skip(problems.TIME_INVALID)
    if (written.param("RANGE") or "").upper() == "THISANDFUTURE":
        raise Skip(problems.OVERRIDE_UNSUPPORTED)
    values = lines.date_times(written)
    if not values:
        raise Skip(problems.TIME_INVALID)
    named = _named(values[0], written.param("TZID"), frame)
    begin, own = read_series(part, frame, notes, single=True)
    return InstanceDraft(
        uid=uid,
        named=named,
        series=own,
        content=content.read(part, all_day=own.all_day, notes=notes),
        organiser=content.organiser(part),
        alarms=content.alarms(part, own.duration, notes),
        utc_start=begin.utc_start,
    )


def _named(value: date | datetime, tzid: str | None, frame: Frame) -> date | datetime:
    """A date or a floating wall time as written; any other time as its instant."""
    if not isinstance(value, datetime) or (value.tzinfo is None and tzid is None):
        return value
    if value.tzinfo is not None:
        return value.astimezone(UTC)
    assert tzid is not None
    try:
        return zones.localise(value, frame.zone(tzid)).astimezone(UTC)
    except ValueError:
        raise Skip(problems.TIME_OUT_OF_RANGE) from None
