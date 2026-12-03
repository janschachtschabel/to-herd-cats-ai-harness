"""What a CalDAV push writes over a resource it read (review M10b-B-2): never take away
at the server what a read left out. Pure; content lines only (RFC 5545 3.1), never a
date or zone resolved (no `icalendar` here: its parser keeps zones process-wide).

- `merged(base, ours)`: `ours` is the whole resource as we model it (`resources.to_ics`),
  `base` the resource's text as last read (`calendar_event_link.remote_text`). Each of
  our VEVENTs is matched with the base's by its RECURRENCE-ID (the master by having
  none; the value's digits compared, so one written in another form is not matched and
  goes as ours alone). In a matched VEVENT our modelled properties (`MODELLED`) are
  ours; every other property of the base stays as it was, with its parameters (CREATED,
  URL, ATTACH, CATEGORIES, CONFERENCE, X- properties). ORGANIZER: the base's line
  where it has one. ATTENDEE: where we organise it (`own`), the base's line of an
  address we send (name, role, answer kept) and ours for a new one; an address we no
  longer send goes. Where she does not (`own` false: organised elsewhere, or read
  lossily), every base ATTENDEE stays and ours are not sent. VALARMs: ours when we send
  any, else the base's; any other component of the base's VEVENT stays. On VCALENDAR:
  ours (VERSION, PRODID, our VTIMEZONEs) and the base's other properties but METHOD.
  A base VEVENT we no longer send (an override deleted here) goes.
- Every ATTENDEE we send carries `SCHEDULE-AGENT=CLIENT` (RFC 6638 7.1), so a server
  that schedules sends nobody anything for it (decision 7: only Google delivers).
- `marked(ours, mark)`: a mirror copy (written whole, never merged) carries
  `X-HERD-COPY:<mark>` (`remote_ids.owner_mark`), so another account reading it knows
  it for a copy of an event here (review M10b-B-1); `copy_mark` reads it back.
- Lines are unfolded when read and folded at 75 octets when written (RFC 5545 3.1),
  never inside a UTF-8 sequence.
"""

import re
from dataclasses import dataclass, field

from app.modules.calendars.attendee_models import fold_address

MAX_BASE_BYTES = 256 * 1024  # larger: not kept, the event is read lossily instead
COPY_KEY = "X-HERD-COPY"
MODELLED = frozenset(
    {
        "UID", "DTSTAMP", "DTSTART", "DTEND", "DURATION", "RRULE", "RDATE", "EXDATE",
        "EXRULE", "RECURRENCE-ID", "SUMMARY", "DESCRIPTION", "LOCATION", "STATUS",
        "CLASS", "TRANSP", "SEQUENCE", "ORGANIZER", "ATTENDEE", COPY_KEY,
    }
)  # fmt: skip
_CALENDAR_OURS = frozenset({"VERSION", "PRODID", "CALSCALE", "METHOD"})
_FOLD = re.compile(r"\r?\n[ \t]")
_DIGITS = re.compile(r"[^0-9]")
_SCHEDULE = "SCHEDULE-AGENT"
_MARK = re.compile(rb"(?m)^X-HERD-COPY:([0-9a-v]{32})\r?$")


@dataclass(slots=True)
class Part:
    name: str
    lines: list[str] = field(default_factory=list)
    children: list["Part"] = field(default_factory=list)


class Unmergeable(Exception):
    """A text that is not one VCALENDAR of lines we can take apart."""


def name_of(line: str) -> str:
    end = len(line)
    for stop in (";", ":"):
        at = line.find(stop)
        if at != -1:
            end = min(end, at)
    return line[:end].strip().upper()


def _value_at(line: str) -> int:
    """Where the value begins: after the first `:` outside a quoted parameter."""
    quoted = False
    for at, char in enumerate(line):
        if char == '"':
            quoted = not quoted
        elif char == ":" and not quoted:
            return at
    return -1


def parse(text: str) -> Part:
    unfolded = _FOLD.sub("", text)
    root = Part("")
    stack = [root]
    for line in unfolded.replace("\r\n", "\n").split("\n"):
        if not line.strip():
            continue
        name = name_of(line)
        value = line[_value_at(line) + 1 :].strip().upper() if _value_at(line) != -1 else ""
        if name == "BEGIN":
            if len(stack) > 6:
                raise Unmergeable()
            part = Part(value)
            stack[-1].children.append(part)
            stack.append(part)
        elif name == "END":
            if len(stack) == 1 or stack[-1].name != value:
                raise Unmergeable()
            stack.pop()
        else:
            stack[-1].lines.append(line)
    calendars = [c for c in root.children if c.name == "VCALENDAR"]
    if len(stack) != 1 or len(calendars) != 1:
        raise Unmergeable()
    return calendars[0]


def _fold(line: str) -> list[str]:
    data = line.encode()
    parts: list[str] = []
    width = 75
    while len(data) > width:
        cut = width
        while cut > 0 and (data[cut] & 0xC0) == 0x80:
            cut -= 1  # never inside a UTF-8 sequence
        parts.append(data[:cut].decode())
        data = data[cut:]
        width = 74  # the leading space counts
    parts.append(data.decode())
    return [parts[0], *(" " + p for p in parts[1:])]


def _write(part: Part, out: list[str]) -> None:
    out.extend(_fold(f"BEGIN:{part.name}"))
    for line in part.lines:
        out.extend(_fold(line))
    for child in part.children:
        _write(child, out)
    out.extend(_fold(f"END:{part.name}"))


def dump(part: Part) -> bytes:
    out: list[str] = []
    _write(part, out)
    return ("\r\n".join(out) + "\r\n").encode()


def _address(line: str) -> str | None:
    at = _value_at(line)
    value = line[at + 1 :].strip() if at != -1 else ""
    if value.lower().startswith("mailto:"):
        value = value[7:]
    return fold_address(value) if value else None


def scheduled_by_client(line: str) -> str:
    """The ATTENDEE line with `SCHEDULE-AGENT=CLIENT`, any other value of it dropped."""
    at = _value_at(line)
    if at == -1:
        return line
    head, value = line[:at], line[at:]
    params, quoted, start = [], False, 0
    for index, char in enumerate(head):
        if char == '"':
            quoted = not quoted
        elif char == ";" and not quoted:
            params.append(head[start:index])
            start = index + 1
    params.append(head[start:])
    kept = [params[0], *(p for p in params[1:] if p.split("=", 1)[0].strip().upper() != _SCHEDULE)]
    return ";".join([*kept, f"{_SCHEDULE}=CLIENT"]) + value


def _recurrence(event: Part) -> str | None:
    for line in event.lines:
        if name_of(line) == "RECURRENCE-ID":
            at = _value_at(line)
            return _DIGITS.sub("", line[at + 1 :]) if at != -1 else ""
    return None


def _attendees(base: Part, ours: Part, own: bool) -> list[str]:
    theirs = [line for line in base.lines if name_of(line) == "ATTENDEE"]
    if not own:
        return theirs
    by_address = {_address(line): line for line in theirs}
    sent = [line for line in ours.lines if name_of(line) == "ATTENDEE"]
    return [by_address.get(_address(line), line) for line in sent]


def _event(base: Part, ours: Part, own: bool) -> Part:
    names = {name_of(line) for line in ours.lines}
    lines = [line for line in ours.lines if name_of(line) not in ("ORGANIZER", "ATTENDEE")]
    organiser = [line for line in base.lines if name_of(line) == "ORGANIZER"]
    lines += organiser or [line for line in ours.lines if name_of(line) == "ORGANIZER"]
    lines += _attendees(base, ours, own)
    lines += [
        line for line in base.lines if name_of(line) not in MODELLED and name_of(line) not in names
    ]
    alarms = [c for c in ours.children if c.name == "VALARM"]
    kept = [c for c in base.children if c.name != "VALARM" or not alarms]
    return Part(ours.name, lines, [*kept, *alarms])


def merged(base: str, ours: bytes, *, own: bool) -> bytes:
    """`ours` written over `base` (see the module); `Unmergeable` when either does not
    take apart."""
    mine, theirs = parse(ours.decode()), parse(base)
    events = {_recurrence(e): e for e in theirs.children if e.name == "VEVENT"}
    names = {name_of(line) for line in mine.lines}
    calendar = Part("VCALENDAR", list(mine.lines))
    calendar.lines += [
        line
        for line in theirs.lines
        if name_of(line) not in _CALENDAR_OURS and name_of(line) not in names
    ]
    for child in mine.children:
        found = events.get(_recurrence(child)) if child.name == "VEVENT" else None
        calendar.children.append(_event(found, child, own) if found is not None else child)
    return _scheduled(calendar)


def whole(ours: bytes, *, mark: str | None = None) -> bytes:
    """`ours` as it is, with `SCHEDULE-AGENT=CLIENT` (and a copy's mark)."""
    calendar = parse(ours.decode())
    if mark is not None:
        for child in calendar.children:
            if child.name == "VEVENT":
                child.lines.append(f"{COPY_KEY}:{mark}")
    return _scheduled(calendar)


def _scheduled(calendar: Part) -> bytes:
    for child in calendar.children:
        if child.name == "VEVENT":
            child.lines = [
                scheduled_by_client(line) if name_of(line) == "ATTENDEE" else line
                for line in child.lines
            ]
    return dump(calendar)


def copy_mark(body: bytes) -> str | None:
    """A copy's mark (`X-HERD-COPY`), found by one bounded scan (never parsed)."""
    found = _MARK.search(body)
    return found.group(1).decode() if found else None
