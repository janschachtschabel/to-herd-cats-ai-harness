"""The reader of a `LIST (SPECIAL-USE)` answer (plan M11 decision 13, Task 9c), beside
`imap_lines.py`, whose bounds and words it shares: pure and counted by fixed bounds.

- `special_use(lines)`: the folder marked `\\Sent` in a `LIST (SPECIAL-USE)` answer
  (Task 9c files the sent copy there): at most `MAX_FOLDER_LINES` lines of at most
  `MAX_LINE` characters; a line it cannot read is skipped; a name of at most
  `MAX_FOLDER_NAME` characters without control characters, else that folder is not
  used; none: no copy.
"""

import re
from typing import NamedTuple

from app.modules.mail.wire.imap_lines import _PRINTABLE, _QUOTED, MAX_LINE, Answer, _refused

MAX_FOLDER_LINES = 500
MAX_FOLDER_NAME = 255

_LIST = re.compile(rb'\(([^()]{0,%d})\) (?:NIL|"(?:[^"\\]|\\["\\])") ' % MAX_LINE, re.I)
_ATOM_NAME = re.compile(rb"[!#$&'+,\-./0-9:;<=>?@A-Z\[^_`a-z|}~]{1,%d}" % MAX_LINE)
_CONTROL = re.compile(r"[\x00-\x1f\x7f-\x9f\u2028\u2029]")


class Folders(NamedTuple):
    sent: str | None


def _folder_name(raw: bytes) -> str | None:
    try:
        name = raw.decode("utf-8")
    except UnicodeDecodeError:
        return None
    if not name or len(name) > MAX_FOLDER_NAME or _CONTROL.search(name):
        return None
    return name


def special_use(lines: Answer) -> Folders:
    """The first selectable folder a `LIST` answer marks `\\Sent`, or none. A line it
    cannot read (8-bit or control characters, another form) is skipped (review
    R9b-8): no copy is better than none found among the rest. Beyond the bounds (more
    than `MAX_FOLDER_LINES` lines, a line or name beyond `MAX_LINE`) the whole answer
    is `mail.protocol`."""
    usable: str | None = None
    count = 0
    at = 0
    while at < len(lines):
        item = lines[at]
        at += 1
        if item is None:
            continue
        count += 1
        if count > MAX_FOLDER_LINES:
            raise _refused()
        if isinstance(item, tuple):
            head, literal = item
            if at < len(lines) and isinstance(lines[at], bytes):
                at += 1  # the rest of the line after the name
            if len(head) > MAX_LINE or len(literal) > MAX_LINE:
                raise _refused()
            found = _sent_name(head, literal)
        else:
            if len(item) > MAX_LINE:
                raise _refused()
            found = _sent_name(item, None)
        if usable is None and found is not None:
            usable = _folder_name(found)
    return Folders(sent=usable)


def _sent_name(line: bytes, literal: bytes | None) -> bytes | None:
    """The name of a selectable `\\Sent` folder on one line, else None (also for a
    line it cannot read)."""
    if _PRINTABLE.fullmatch(line) is None:
        return None
    if literal is not None:
        if not line.endswith(b"{%d}" % len(literal)):
            return None
        line = line[: line.rindex(b"{")]
    found = _LIST.match(line)
    if found is None:
        return None
    rest = line[found.end() :]
    if literal is not None and rest:
        return None
    raw = literal if literal is not None else _list_name(rest)
    flags = {flag.lower() for flag in found.group(1).split(b" ")}
    if b"\\sent" not in flags or flags & {b"\\noselect", b"\\nonexistent"}:
        return None
    return raw


def _list_name(rest: bytes) -> bytes | None:
    if (quoted := _QUOTED.fullmatch(rest)) is not None:
        return re.sub(rb"\\([\"\\])", rb"\1", quoted.group(1))
    if _ATOM_NAME.fullmatch(rest) is not None:
        return rest
    return None
