"""The content lines of one iCalendar text, taken apart and put together again (RFC
5545 3.1; review M10b-B-2, `merge.py`). Pure; no `icalendar` here (its parser keeps
zones process-wide).

- `parse`: lines unfolded, components nested (≤ 6 deep); exactly one VCALENDAR, else
  `Unmergeable`.
- `dump`: lines folded at 75 octets, never inside a UTF-8 sequence, CRLF.
- `scheduled_by_client`: an ATTENDEE line with `SCHEDULE-AGENT=CLIENT` (RFC 6638 7.1).
"""

import re
from dataclasses import dataclass, field

_FOLD = re.compile(r"\r?\n[ \t]")
SCHEDULE = "SCHEDULE-AGENT"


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


def value_at(line: str) -> int:
    """Where the value begins: after the first `:` outside a quoted parameter."""
    quoted = False
    for at, char in enumerate(line):
        if char == '"':
            quoted = not quoted
        elif char == ":" and not quoted:
            return at
    return -1


def value_of(line: str) -> str:
    at = value_at(line)
    return line[at + 1 :].strip() if at != -1 else ""


def params_of(line: str) -> list[str]:
    """The line's name and its parameters (`NAME=value`), split outside quotes."""
    at = value_at(line)
    head = line[:at] if at != -1 else line
    params, quoted, start = [], False, 0
    for index, char in enumerate(head):
        if char == '"':
            quoted = not quoted
        elif char == ";" and not quoted:
            params.append(head[start:index])
            start = index + 1
    params.append(head[start:])
    return params


def param(line: str, key: str) -> str | None:
    """The value of the line's parameter `key` (unquoted), or None."""
    for item in params_of(line)[1:]:
        name, _, value = item.partition("=")
        if name.strip().upper() == key:
            return value.strip().strip('"')
    return None


def parse(text: str) -> Part:
    unfolded = _FOLD.sub("", text)
    root = Part("")
    stack = [root]
    for line in unfolded.replace("\r\n", "\n").split("\n"):
        if not line.strip():
            continue
        name = name_of(line)
        value = value_of(line).upper()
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


def scheduled_by_client(line: str) -> str:
    """The ATTENDEE line with `SCHEDULE-AGENT=CLIENT`, any other value of it dropped."""
    at = value_at(line)
    if at == -1:
        return line
    params = params_of(line)
    kept = [params[0], *(p for p in params[1:] if p.split("=", 1)[0].strip().upper() != SCHEDULE)]
    return ";".join([*kept, f"{SCHEDULE}=CLIENT"]) + line[at:]
