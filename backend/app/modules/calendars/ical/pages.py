"""Several iCalendar bodies read as one (plan M10 task 15, review R15-1): a CalDAV page
holds up to 100 resources, each its own file, and the work of reading them is one
budget, never a fresh `WORK_LIMIT` per body; pure.

- `parse_many`: each body through `reading.parse` under one shared `Budget` (once it is
  spent, the bodies left are `ical.over_budget`, so they read as no series).
- `frame`/`unframe`: the bodies (or the answers) as one byte string, each prefixed by
  its length (8 bytes, big-endian), for a child process's stdin and stdout
  (`ical_bounded.parse_many_bounded`); anything else is `ValueError`.
"""

from app.modules.calendars.ical import reading
from app.modules.calendars.ical.budget import Budget

_LENGTH = 8


def parse_many(bodies: list[bytes], *, default_zone: str, limit: int) -> list[reading.Parsed]:
    budget = Budget()
    return [
        reading.parse(body, default_zone=default_zone, limit=limit, budget=budget)
        for body in bodies
    ]


def frame(parts: list[bytes]) -> bytes:
    return b"".join(len(part).to_bytes(_LENGTH, "big") + part for part in parts)


def unframe(data: bytes) -> list[bytes]:
    parts: list[bytes] = []
    at = 0
    while at < len(data):
        if at + _LENGTH > len(data):
            raise ValueError("cut frame")
        size = int.from_bytes(data[at : at + _LENGTH], "big")
        at += _LENGTH
        if at + size > len(data):
            raise ValueError("cut frame")
        parts.append(data[at : at + size])
        at += size
    return parts
