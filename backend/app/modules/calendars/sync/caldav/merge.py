"""What a CalDAV push writes over a resource it read (review M10b-B-2): never take away
at the server what a read left out. Pure; content lines only (`merge_lines.py`), never
a date or zone resolved but by its name (`merge_match.py`).

- `merged(base, ours, own=)`: `ours` is the whole resource as we model it
  (`resources.to_ics`), `base` the resource's text as last read
  (`calendar_event_link.remote_text`). Each of our VEVENTs is matched with the base's
  by the occurrence its RECURRENCE-ID names, whatever form either wrote it in (the
  master by having none; re-check RC-M10b-5); a base override named in a form we
  cannot read (a zone unknown by name) that matches none of ours is `Unmergeable`.
- Where she organises it and the read was whole (`own`): in a matched VEVENT our
  modelled properties (`MODELLED`) are ours; every other property of the base stays as
  it was, with its parameters (CREATED, URL, ATTACH, CATEGORIES, CONFERENCE, X-
  properties). ORGANIZER: the base's line where it has one. ATTENDEE: the base's line
  of an address we send, as the server wrote it (name, role, answer, its scheduling),
  ours for a new one; an address we no longer send goes. VALARMs: ours when we send
  any, else the base's; any other component of the base's VEVENT stays. On VCALENDAR:
  ours (VERSION, PRODID, our VTIMEZONEs), the base's VTIMEZONEs ours lack and the
  base's other properties but METHOD. A base override we no longer send (deleted here)
  goes.
- Where she does not (`own` false: organised elsewhere, or read lossily; re-check
  RC-M10b-1, as Google's `held_out`): the base stays whole and only TRANSP is ours in
  each VEVENT we send; an occurrence whose busy she changed here that the base has no
  override for is added as the base series' lines at our times (with the VTIMEZONEs it
  needs). Nothing the read cut, no rule, text, guest or override, is written. A base
  override in a zone unknown by name that matches none of ours is `Unmergeable` here
  too (re-check RC2-M10b-2: else ours would go beside it as a second one).
- `SCHEDULE-AGENT=CLIENT` (RFC 6638 7.1) only on the ATTENDEE lines we add, so a server
  that schedules sends nobody anything for them (decision 7: only Google delivers); the
  lines the server wrote stay as they were, its scheduling of guests it invited stays
  its own (ruling on the re-check).
- `whole(ours, mark=)`: a new resource, every ATTENDEE ours; a mirror copy (written
  whole, never merged) carries `X-HERD-COPY:<mark>` (`remote_ids.owner_mark`), so
  another account reading it knows it for a copy of an event here (review M10b-B-1);
  `copy_mark` reads it back.
"""

import re

from app.modules.calendars.attendee_models import fold_address
from app.modules.calendars.sync.caldav.merge_lines import (
    Part,
    Unmergeable,
    dump,
    name_of,
    param,
    parse,
    scheduled_by_client,
    value_of,
)
from app.modules.calendars.sync.caldav.merge_match import key_of, series_zone

__all__ = ["Unmergeable", "copy_mark", "merged", "scheduled_by_client", "whole"]

MAX_BASE_BYTES = 256 * 1024  # larger: not kept, the event is read lossily instead
COPY_KEY = "X-HERD-COPY"
MODELLED = frozenset(
    {
        "UID", "DTSTAMP", "DTSTART", "DTEND", "DURATION", "RRULE", "RDATE", "EXDATE",
        "EXRULE", "RECURRENCE-ID", "SUMMARY", "DESCRIPTION", "LOCATION", "STATUS",
        "CLASS", "TRANSP", "SEQUENCE", "ORGANIZER", "ATTENDEE", COPY_KEY,
    }
)  # fmt: skip
_SERIES_ONLY = frozenset({"RRULE", "RDATE", "EXDATE", "EXRULE"})
_OCCURRENCE = frozenset({"DTSTART", "DTEND", "DURATION", "RECURRENCE-ID", "TRANSP", "DTSTAMP"})
_CALENDAR_OURS = frozenset({"VERSION", "PRODID", "CALSCALE", "METHOD"})
_MARK = re.compile(rb"(?m)^X-HERD-COPY:([0-9a-v]{32})\r?$")


def _address(line: str) -> str | None:
    value = value_of(line)
    if value.lower().startswith("mailto:"):
        value = value[7:]
    return fold_address(value) if value else None


def _scheduled(lines: list[str]) -> list[str]:
    return [scheduled_by_client(line) if name_of(line) == "ATTENDEE" else line for line in lines]


def _attendees(base: Part, ours: Part) -> list[str]:
    by_address = {_address(line): line for line in base.lines if name_of(line) == "ATTENDEE"}
    sent = [line for line in ours.lines if name_of(line) == "ATTENDEE"]
    return [by_address.get(_address(line)) or scheduled_by_client(line) for line in sent]


def _event(base: Part, ours: Part) -> Part:
    names = {name_of(line) for line in ours.lines}
    lines = [line for line in ours.lines if name_of(line) not in ("ORGANIZER", "ATTENDEE")]
    organiser = [line for line in base.lines if name_of(line) == "ORGANIZER"]
    lines += organiser or [line for line in ours.lines if name_of(line) == "ORGANIZER"]
    lines += _attendees(base, ours)
    lines += [
        line for line in base.lines if name_of(line) not in MODELLED and name_of(line) not in names
    ]
    alarms = [c for c in ours.children if c.name == "VALARM"]
    kept = [c for c in base.children if c.name != "VALARM" or not alarms]
    return Part(ours.name, lines, [*kept, *alarms])


def _zones(calendar: Part) -> dict[str | None, Part]:
    found: dict[str | None, Part] = {}
    for child in calendar.children:
        if child.name == "VTIMEZONE":
            tzid = next((value_of(x) for x in child.lines if name_of(x) == "TZID"), None)
            found[tzid] = child
    return found


def _events(calendar: Part, zone: str | None) -> dict[str | None, Part]:
    return {key_of(c, zone): c for c in calendar.children if c.name == "VEVENT"}


def _own(theirs: Part, mine: Part) -> Part:
    events = _events(theirs, series_zone(theirs))
    zones = _zones(mine)
    calendar = Part("VCALENDAR", list(mine.lines))
    names = {name_of(line) for line in mine.lines}
    calendar.lines += [
        line
        for line in theirs.lines
        if name_of(line) not in _CALENDAR_OURS and name_of(line) not in names
    ]
    calendar.children += [z for tzid, z in _zones(theirs).items() if tzid not in zones]
    our_zone = series_zone(mine)
    for child in mine.children:
        if child.name != "VEVENT":
            calendar.children.append(child)
            continue
        found = events.pop(key_of(child, our_zone), None)
        if found is None:
            calendar.children.append(Part(child.name, _scheduled(child.lines), child.children))
        else:
            calendar.children.append(_event(found, child))
    if any(key is not None and key.startswith("U:") for key in events):
        raise Unmergeable()  # a base override we cannot place: neither kept nor dropped
    return calendar


def _transp(base: Part, ours: Part) -> Part:
    transp = [line for line in ours.lines if name_of(line) == "TRANSP"]
    if not transp:
        return base
    lines = [line for line in base.lines if name_of(line) != "TRANSP"]
    return Part(base.name, [*lines, *transp], base.children)


def _occurrence(master: Part, ours: Part) -> Part:
    """An occurrence the base has no override for: the base series' lines at our times."""
    lines = [
        line
        for line in master.lines
        if name_of(line) not in _OCCURRENCE and name_of(line) not in _SERIES_ONLY
    ]
    lines += [line for line in ours.lines if name_of(line) in _OCCURRENCE]
    return Part(master.name, lines, list(master.children))


def _held(theirs: Part, mine: Part) -> Part:
    ours = _events(mine, series_zone(mine))
    base_zone = series_zone(theirs)
    calendar = Part("VCALENDAR", list(theirs.lines))
    master, seen = None, set()
    for child in theirs.children:
        if child.name != "VEVENT":
            calendar.children.append(child)
            continue
        key = key_of(child, base_zone)
        master = child if key is None else master
        seen.add(key)
        found = ours.get(key)
        calendar.children.append(_transp(child, found) if found is not None else child)
    if any(key is not None and key.startswith("U:") and key not in ours for key in seen):
        raise Unmergeable()  # a base override we cannot place (re-check RC2-M10b-2)
    added = [
        _occurrence(master, child)
        for key, child in ours.items()
        if master is not None and key is not None and key not in seen
    ]
    if added:
        have = _zones(theirs)
        needed = {param(line, "TZID") for event in added for line in event.lines}
        zones = [z for tzid, z in _zones(mine).items() if tzid in needed and tzid not in have]
        calendar.children = [*zones, *calendar.children, *added]
    return calendar


def merged(base: str, ours: bytes, *, own: bool) -> bytes:
    """`ours` written over `base` (see the module); `Unmergeable` when either does not
    take apart."""
    mine, theirs = parse(ours.decode()), parse(base)
    return dump(_own(theirs, mine) if own else _held(theirs, mine))


def whole(ours: bytes, *, mark: str | None = None) -> bytes:
    """`ours` as it is, every ATTENDEE with `SCHEDULE-AGENT=CLIENT` (and a copy's mark)."""
    calendar = parse(ours.decode())
    for child in calendar.children:
        if child.name == "VEVENT":
            child.lines = _scheduled(child.lines)
            if mark is not None:
                child.lines.append(f"{COPY_KEY}:{mark}")
    return dump(calendar)


def copy_mark(body: bytes) -> str | None:
    """A copy's mark (`X-HERD-COPY`), found by one bounded scan (never parsed)."""
    found = _MARK.search(body)
    return found.group(1).decode() if found else None
