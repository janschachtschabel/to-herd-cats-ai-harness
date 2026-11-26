"""Writing iCalendar (plan M10 decision 10: "Schreiben streng"): only the RFC's forms.

- A start with a zone is `DTSTART;TZID=<IANA>:<wall time>` with a VTIMEZONE for that
  zone (written once, before the first event that names it; from `zoneinfo`, covering
  1900 to 2399 with yearly rules for today's changes: `vtimezone_out`); one in
  UTC is written as an instant (`…Z`); all-day as `VALUE=DATE`.
- The end is `DTEND` in the start's form, or `DURATION` (hours, minutes, seconds:
  exact) where the end's wall time would not read back as the same instant (the second
  of a doubled hour).
- RRULE is the canonical text (`UNTIL` in UTC for a start with a zone, a date for an
  all-day one); RDATE, EXDATE and every RECURRENCE-ID are in the start's form (a
  detached instance's, `ExportEvent.instance_of`, in its series' form).
- TRANSP is always written (all-day events are free by default here, not in RFC 5545).
- A redacted series or override (decision 3, R7a-13) carries only what busy time needs:
  its times (DTSTART, DTEND or DURATION, RRULE, RDATE, EXDATE, RECURRENCE-ID), TRANSP,
  `CLASS:PRIVATE`, `STATUS:CONFIRMED` (`CANCELLED` for a cancelled one: a feed's
  tombstone must free the time; tentative is not told) and a DTSTAMP of the moment of
  writing (`now`), never the last change. A redacted series is written under the
  caller's opaque UID (`ExportEvent.opaque_uid`, R7a-5), its overrides too. A visible
  override is stamped with its own last change (`ExportOverride.stamp`), else the
  series'.
- A parameter value that holds a backslash (an attendee's name) is quoted, `^` and `"`
  are written by RFC 6868 (re-check RC7a-7).
- Texts lose control characters; U+2028, U+2029 and U+0085 become line breaks
  (escaped `\\n`), so no reader that splits lines on them sees a property begin (R7a-12);
  a UID is one line.
"""

from collections.abc import Iterable, Iterator
from datetime import UTC, datetime, timedelta

from icalendar import Alarm, Calendar, Event, vCalAddress, vDuration, vText
from icalendar.prop import vInline

from app.modules.calendars import recurrence, zones
from app.modules.calendars.ical import lines, vtimezone_out
from app.modules.calendars.ical.drafts import (
    AttendeeDraft,
    Content,
    ExportEvent,
    Response,
    Role,
    Status,
    Visibility,
)
from app.modules.calendars.recurrence import Series

PRODID = "-//to-herd-cats-ai//calendar//EN"
_UTC = "UTC"  # written as instants (`…Z`), the zone a series in UTC is read back in
_PARTSTAT = {
    Response.NEEDS_ACTION: "NEEDS-ACTION",
    Response.ACCEPTED: "ACCEPTED",
    Response.TENTATIVE: "TENTATIVE",
    Response.DECLINED: "DECLINED",
}
_END = b"END:VCALENDAR\r\n"
_QUOTED_IN_CN = " '\\"  # icalendar's own (space, apostrophe) and a backslash


def calendar_ics(events: Iterable[ExportEvent], *, name: str, now: datetime) -> Iterator[bytes]:
    """A calendar named `name`, one chunk per event (with the VTIMEZONEs it needs
    first); `now` (aware) is the moment of writing, a redacted part's DTSTAMP."""
    writer = Writer(name=name, now=now)
    yield writer.head()
    for event in events:
        yield writer.event(event)
    yield writer.end()


def event_ics(event: ExportEvent, *, now: datetime) -> bytes:
    writer = Writer(name=None, now=now)
    return writer.head() + writer.event(event) + writer.end()


class Writer:
    """`calendar_ics` piece by piece, for a caller whose events arrive in pages (an
    export streamed from the database): the head, one chunk per event (each zone's
    VTIMEZONE before the first event naming it), the end."""

    def __init__(self, *, name: str | None, now: datetime) -> None:
        if now.tzinfo is None:
            raise ValueError("now must be aware: it is never read in the process's zone")
        self.name, self.now = name, now
        self.written: set[str] = set()

    def head(self) -> bytes:
        head = Calendar()
        head.add("VERSION", "2.0")
        head.add("PRODID", PRODID)
        head.add("CALSCALE", "GREGORIAN")
        if self.name is not None:
            head.add("NAME", vText(_text(self.name)))
            head.add("X-WR-CALNAME", vText(_text(self.name)))
        written: bytes = head.to_ical()
        return written.removesuffix(_END)

    def event(self, event: ExportEvent) -> bytes:
        chunk = b""
        shapes = (event.series, event.instance_of, *(o.series for o in event.overrides))
        for series in shapes:
            zone = series.tzid if series is not None else None
            if zone is not None and zone != _UTC and zone not in self.written:
                self.written.add(zone)
                chunk += vtimezone_out.vtimezone(zone)
        return chunk + b"".join(part.to_ical() for part in _vevents(event, self.now))

    @staticmethod
    def end() -> bytes:
        return _END


def _vevents(event: ExportEvent, now: datetime) -> Iterator[Event]:
    uid = (event.opaque_uid or "") if event.redacted else event.uid
    stamp = now if event.redacted else event.stamp
    master = _vevent(uid, stamp, event.series, event.content, event.redacted)
    if not event.redacted:
        organiser = lines.valid_address(event.organiser or "")
        if organiser is not None:
            master.add("ORGANIZER", vCalAddress(f"mailto:{organiser}"))
        for minutes in event.alarms:
            master.add_component(_alarm(minutes, event.content.title))
    if event.instance_of is not None and event.recurrence_id is not None:
        master.add(*_moment("RECURRENCE-ID", event.instance_of, event.recurrence_id))
    yield master
    for override in event.overrides:
        own = now if event.redacted or override.redacted else override.stamp or event.stamp
        part = _vevent(uid, own, override.series, override.content, override.redacted)
        part.add(*_moment("RECURRENCE-ID", event.series, override.recurrence_id))
        yield part


def _vevent(uid: str, stamp: datetime, series: Series, content: Content, redacted: bool) -> Event:
    part = Event()
    part.add("UID", _uid(uid))
    part.add("DTSTAMP", stamp.astimezone(UTC))
    part.add(*_moment("DTSTART", series, series.start))
    _end(part, series)
    if series.rrule:
        part.add("RRULE", vInline(recurrence.check_rule(series.rrule)))
    if series.rdates:
        part.add(*_moments("RDATE", series, series.rdates))
    if series.exdates:
        part.add(*_moments("EXDATE", series, series.exdates))
    status = content.status
    if redacted and status is not Status.CANCELLED:
        status = Status.CONFIRMED
    part.add("STATUS", status.value.upper())
    part.add("TRANSP", "OPAQUE" if content.busy else "TRANSPARENT")
    if redacted or content.visibility is Visibility.PRIVATE:
        part.add("CLASS", "PRIVATE")
    if redacted:
        return part
    part.add("SEQUENCE", content.sequence)
    for key, text in (
        ("SUMMARY", content.title),
        ("LOCATION", content.location),
        ("DESCRIPTION", content.description),
    ):
        if text:
            part.add(key, _text(text))
    for attendee in content.attendees:
        if (written := _attendee(attendee)) is not None:
            part.add("ATTENDEE", written)
    return part


def _moment(key: str, series: Series, wall: datetime) -> tuple[str, object, dict[str, str]]:
    if series.all_day:
        return key, wall.date(), {}
    if series.tzid == _UTC:
        return key, wall.replace(tzinfo=UTC), {}
    return key, wall, {"TZID": series.tzid or ""}


def _moments(
    key: str, series: Series, walls: tuple[datetime, ...]
) -> tuple[str, object, dict[str, str]]:
    values = [_moment(key, series, wall)[1] for wall in walls]
    return key, values, _moment(key, series, series.start)[2]


def _end(part: Event, series: Series) -> None:
    if series.all_day:
        part.add("DTEND", (series.start + series.duration).date())
        return
    tzid = series.tzid or "UTC"
    begin = zones.localise(series.start, tzid)
    end = begin + series.duration
    wall = zones.wall(end, tzid)
    if zones.localise(wall, tzid) == end:
        part.add(*_moment("DTEND", series, wall))
    else:
        part.add("DURATION", vInline(_exact(series.duration)))


def _exact(duration: timedelta) -> str:
    """A duration in hours, minutes and seconds: never nominal days."""
    seconds = int(duration.total_seconds())
    hours, rest = divmod(seconds, 3600)
    minutes, seconds = divmod(rest, 60)
    text = "".join(f"{n}{unit}" for n, unit in ((hours, "H"), (minutes, "M"), (seconds, "S")) if n)
    return f"PT{text or '0S'}"


def _alarm(minutes: int, title: str) -> Alarm:
    alarm = Alarm()
    alarm.add("ACTION", "DISPLAY")
    alarm.add("DESCRIPTION", _text(title) or "Reminder")
    alarm.add("TRIGGER", vDuration(-timedelta(minutes=minutes)))
    return alarm


def _attendee(attendee: AttendeeDraft) -> vCalAddress | None:
    email = lines.valid_address(attendee.email)
    if email is None:
        return None  # nothing that is no address goes out
    address = vCalAddress(f"mailto:{email}")
    if name := lines.one_line(attendee.name or ""):
        # quoted where it holds a backslash, read verbatim inside quotes (RC7a-7);
        # `^` and `"` are written by RFC 6868 either way
        address.params.quote_also = {"CN": _QUOTED_IN_CN}
        address.params["CN"] = name
    optional = attendee.role is Role.OPTIONAL
    address.params["ROLE"] = "OPT-PARTICIPANT" if optional else "REQ-PARTICIPANT"
    address.params["PARTSTAT"] = _PARTSTAT[attendee.response]
    return address


def _text(text: str) -> str:
    """A text as TEXT can carry it: line breaks (also U+2028, U+2029, U+0085) as `\\n`
    (escaped by `vText`), no other control character, never a bare carriage return."""
    return lines.clean(text.replace("\r\n", "\n").replace("\r", "\n"))


def _uid(uid: str) -> str:
    return lines.one_word(uid)
