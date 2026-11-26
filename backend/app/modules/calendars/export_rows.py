"""Stored events as iCalendar writes them (plan M10 task 7b, decisions 3 and 10): pure.

- Every row goes as its reader sees it (`sight.of`, judged by the caller): `FULL` with
  its content, its addresses and, on the series, the reader's own reminders as
  alarms; `BUSY` redacted (`ical.writing` writes its times and "busy" only) under an
  opaque UID made for this reader (`opaque.opaque_uid`, `Purpose.EXPORT`, the reader's
  id as audience: stable across her exports, never joinable with another's); an
  override she does not see at all is left out as if its occurrence were deleted (an
  EXDATE), as the window leaves it out. An override written alone
  (`as_instance`) is a detached instance of its series (R7b-1).
- Without `HERD_SECRET_KEY` there is no key for the opaque UID: a redacted series is
  left out (`None`) and a redacted override as one she does not see; never a plain
  copy. The caller counts what it left out.
- `stamp` (DTSTAMP) is the moment of writing: a row keeps no time of its last change.
- A feed (task 8a) writes the same way for its reader under `Purpose.FEED` (the feed's
  id as audience), and a tombstone as cancelled (`as_cancelled`): its times and
  `STATUS:CANCELLED`, under the UID the reader knew it by.
"""

from collections.abc import Sequence
from dataclasses import dataclass, replace
from datetime import datetime

from app.modules.calendars.attendee_models import CalendarEventAttendee
from app.modules.calendars.event_models import CalendarEvent
from app.modules.calendars.event_times import placed_series, series_of
from app.modules.calendars.ical.drafts import (
    AttendeeDraft,
    Content,
    ExportEvent,
    ExportOverride,
    Response,
    Role,
    Status,
    Visibility,
)
from app.modules.calendars.ical.opaque import Purpose, opaque_uid
from app.modules.calendars.recurrence import SeriesInvalid
from app.modules.calendars.sight import Sight


@dataclass(frozen=True, slots=True)
class Reader:
    """Who the export is for: the opaque UIDs' audience (the exporter's id, or a feed's
    id with `Purpose.FEED`) and the key for them (None without `HERD_SECRET_KEY`)."""

    audience: str
    key: bytes | None
    purpose: Purpose = Purpose.EXPORT


@dataclass(frozen=True, slots=True)
class Row:
    event: CalendarEvent
    sight: Sight
    addresses: Sequence[CalendarEventAttendee] = ()


def _attendee(attendee: CalendarEventAttendee) -> AttendeeDraft:
    return AttendeeDraft(
        email=attendee.email or "",
        name=attendee.name or None,
        role=Role(attendee.role),
        response=Response(attendee.response),
    )


def _content(row: Row) -> Content:
    event = row.event
    if row.sight is not Sight.FULL:
        return Content(status=Status(event.status), busy=event.busy)
    return Content(
        title=event.title,
        location=event.location,
        description=event.description,
        status=Status(event.status),
        visibility=Visibility(event.visibility),
        busy=event.busy,
        sequence=event.sequence,
        attendees=tuple(_attendee(a) for a in row.addresses),
    )


def _hidden(sight: Sight, reader: Reader) -> bool:
    return sight is Sight.NONE or (sight is Sight.BUSY and reader.key is None)


def export_event(
    series: Row, overrides: Sequence[Row], alarms: Sequence[int], reader: Reader, now: datetime
) -> ExportEvent | None:
    """The series (or single event) and its overrides as one `ExportEvent`; None when
    it cannot be written for this reader (redacted without a key, or a stored series
    that no longer reads)."""
    master = series.event
    redacted = series.sight is not Sight.FULL
    if _hidden(series.sight, reader):
        return None
    try:
        shape = placed_series(master)
        parts = []
        hidden: list[datetime] = []
        for override in overrides:
            wall = override.event.recurrence_id
            if wall is None:
                continue
            if _hidden(override.sight, reader):
                hidden.append(wall)
                continue
            parts.append(
                ExportOverride(
                    recurrence_id=wall,
                    series=placed_series(override.event),
                    content=_content(override),
                    redacted=override.sight is not Sight.FULL,
                )
            )
    except (SeriesInvalid, ValueError):
        return None
    if hidden:
        shape = replace(shape, exdates=tuple(sorted({*shape.exdates, *hidden})))
    return ExportEvent(
        uid=master.uid,
        series=shape,
        content=_content(series),
        stamp=now,
        organiser=master.organizer_email if not redacted else None,
        overrides=tuple(parts),
        alarms=tuple(alarms) if not redacted else (),
        redacted=redacted,
        opaque_uid=_opaque(master, redacted, reader),
    )


def as_cancelled(row: Row, reader: Reader, now: datetime) -> ExportEvent | None:
    """A deleted series or single event (a tombstone) as its reader sees it: its times
    and "cancelled", nothing else, under the UID she knew it by (her opaque one when
    she sees it as "busy"); None when it cannot be written for her."""
    if _hidden(row.sight, reader):
        return None
    redacted = row.sight is not Sight.FULL
    try:
        shape = placed_series(row.event)
    except (SeriesInvalid, ValueError):
        return None
    return ExportEvent(
        uid=row.event.uid,
        series=shape,
        content=Content(status=Status.CANCELLED, busy=row.event.busy),
        stamp=now,
        redacted=redacted,
        opaque_uid=_opaque(row.event, redacted, reader),
    )


def _opaque(master: CalendarEvent, redacted: bool, reader: Reader) -> str | None:
    if not redacted or reader.key is None:
        return None
    return opaque_uid(master.uid, key=reader.key, purpose=reader.purpose, audience=reader.audience)


def as_instance(
    alone: ExportEvent, series: CalendarEvent, recurrence_id: datetime
) -> ExportEvent | None:
    """An override written by `export_event` on its own, as the detached instance of
    `series` it is (R7b-1): under the series' UID (the override's: they share it; the
    reader's opaque one where redacted), naming its occurrence in the series' form,
    never a series of its own. None when the stored series no longer reads."""
    try:
        shape = series_of(series)
    except (SeriesInvalid, ValueError):
        return None
    return replace(alone, instance_of=shape, recurrence_id=recurrence_id)
