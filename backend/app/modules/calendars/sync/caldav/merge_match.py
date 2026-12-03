"""Which VEVENT of a resource names which occurrence (re-check RC-M10b-5): overrides
are matched by the occurrence their RECURRENCE-ID names, whatever form the server wrote
it in (`…Z`, a TZID, a floating time, a date). Pure; a zone only by its name
(`ical.zones.by_name`: IANA, the Windows table, a TZID's last parts), never a file's
VTIMEZONE.

`key_of(event, zone)`: None for the master (no RECURRENCE-ID); `D:<date>` for a date;
`I:<UTC instant>` for a time in UTC, in a zone we know by name, or floating (read in
the series' zone `zone`, the master's DTSTART); `F:<digits>` floating in a floating
series; `U:<line>` for anything else (a zone we do not know by name: matched by its
text alone, and an unmatched one makes the merge refuse, `merge.py`).
"""

import re
from datetime import UTC, datetime

from app.modules.calendars import zones
from app.modules.calendars.ical.zones import by_name
from app.modules.calendars.sync.caldav.merge_lines import Part, name_of, param, value_of

_DATE = re.compile(r"^\d{8}$")
_TIME = re.compile(r"^(\d{8}T\d{6})(Z?)$")


def _line(event: Part, name: str) -> str | None:
    return next((line for line in event.lines if name_of(line) == name), None)


def series_zone(calendar: Part) -> str | None:
    """The zone the master's DTSTART names (`UTC` for `…Z`), None when floating, a date
    or a zone we do not know by name."""
    for event in calendar.children:
        if event.name == "VEVENT" and _line(event, "RECURRENCE-ID") is None:
            start = _line(event, "DTSTART")
            if start is None:
                return None
            if value_of(start).upper().endswith("Z"):
                return "UTC"
            tzid = param(start, "TZID")
            return by_name(tzid) if tzid else None
    return None


def _instant(wall: str, zone: str) -> str | None:
    try:
        at = zones.localise(datetime.strptime(wall, "%Y%m%dT%H%M%S"), zone)
    except ValueError:
        return None
    return f"I:{at.astimezone(UTC):%Y%m%dT%H%M%S}"


def key_of(event: Part, zone: str | None) -> str | None:
    line = _line(event, "RECURRENCE-ID")
    if line is None:
        return None
    value = value_of(line).upper()
    if _DATE.match(value):
        return f"D:{value}"
    found = _TIME.match(value)
    if found is not None:
        wall, utc = found.groups()
        tzid = param(line, "TZID")
        named = "UTC" if utc else (by_name(tzid) if tzid else zone)
        if named is not None and (key := _instant(wall, named)) is not None:
            return key
        if not utc and tzid is None:
            return f"F:{wall}"
    return f"U:{line}"
