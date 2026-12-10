"""The small readers of an IMAP server's words (plan M11 decision 13): pure, counted
by fixed bounds, and the only code that looks into an answer's text. No `ENVELOPE`
and no `BODYSTRUCTURE` is ever asked for, so nothing parses one.

- `fetch_prefix(line)`: the line of one FETCH answer, `<seq> (<items>)`, with the
  literal itself taken out (`entries` joins the part before the literal and the part
  after it). At most `MAX_LINE` characters, printable ASCII only; the items `UID`,
  `FLAGS`, `RFC822.SIZE`, `INTERNALDATE` and one `BODY[...]` (a literal's size, `NIL`
  or a quoted string), each at most once, in any order; numbers at most
  `MAX_DIGITS` digits, at most `MAX_FLAGS` flags of at most `MAX_FLAG` characters, the
  date in its one fixed form (read in UTC; outside 1970–2399 unknown, None). Anything
  else is `mail.protocol`.
- `entries(data)`: what `imaplib` collected for FETCH, as (prefix, body) pairs.
- `special_use(lines)`: the folder marked `\\Sent` in a `LIST (SPECIAL-USE)` answer
  (Task 9c files the sent copy there): at most `MAX_FOLDER_LINES` lines of at most
  `MAX_LINE` characters; a line it cannot read is skipped; a name of at most
  `MAX_FOLDER_NAME` characters without control characters, else that folder is not
  used; none: no copy.
- `number`, `search_uids`: the numbers of `EXAMINE` and `SEARCH` answers.
- `imap_date`: a day as IMAP's `SEARCH` writes it (English month names, never the
  locale's).
"""

import re
from collections.abc import Sequence
from datetime import UTC, date, datetime, timedelta, timezone
from typing import NamedTuple

from app.modules.mail.provider import PROTOCOL, MailFailed

MAX_LINE = 1_000
MAX_DIGITS = 20
MAX_FLAGS = 20
MAX_FLAG = 64
MAX_FOLDER_LINES = 500
MAX_FOLDER_NAME = 255
LARGEST_UID = 2**32 - 1
FIRST_YEAR, LAST_YEAR = 1970, 2399  # an arrival outside them is unknown

MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
_MONTH = {name.lower(): number for number, name in enumerate(MONTHS, start=1)}

_PRINTABLE = re.compile(rb"[ -~]*")
_START = re.compile(rb"[0-9]{1,20} \(")
_NAME = re.compile(rb"[A-Za-z0-9.]{1,20}")
_NUMBER = re.compile(rb" ([0-9]{1,20})")
_FLAGS = re.compile(rb" \(([^()]{0,%d})\)" % MAX_LINE)
_FLAG = re.compile(rb"\\?[!#$&'+,\-./0-9:;<=>?@A-Z\[^_`a-z|}~]{1,%d}" % MAX_FLAG)
_DATE = re.compile(
    rb' "( [0-9]|[0-9]{1,2})-([A-Za-z]{3})-([0-9]{4}) '
    rb'([0-9]{2}):([0-9]{2}):([0-9]{2}) ([+-])([0-9]{2})([0-9]{2})"'
)
_SECTION = re.compile(rb"\[([ -\\^-~]{0,200})\](?:<[0-9]{1,20}>)? ")
_LITERAL = re.compile(rb"\{([0-9]{1,20})\}")
_QUOTED = re.compile(rb'"((?:[^"\\]|\\["\\]){0,%d})"' % MAX_LINE)
_NIL = re.compile(rb"NIL", re.IGNORECASE)
_UID = re.compile(rb"[1-9][0-9]{0,9}")
_LIST = re.compile(rb'\(([^()]{0,%d})\) (?:NIL|"(?:[^"\\]|\\["\\])") ' % MAX_LINE, re.I)
_ATOM_NAME = re.compile(rb"[!#$&'+,\-./0-9:;<=>?@A-Z\[^_`a-z|}~]{1,%d}" % MAX_LINE)
_CONTROL = re.compile(r"[\x00-\x1f\x7f-\x9f\u2028\u2029]")


class Prefix(NamedTuple):
    uid: int | None
    flags: tuple[str, ...] | None
    size: int | None
    internal_date: datetime | None
    body: int | bytes | None  # int: a literal of so many bytes; bytes: given inline


class Entry(NamedTuple):
    prefix: Prefix
    body: bytes | None


class Folders(NamedTuple):
    sent: str | None


def _refused() -> MailFailed:
    return MailFailed(PROTOCOL)


def _line(line: bytes) -> bytes:
    if len(line) > MAX_LINE or _PRINTABLE.fullmatch(line) is None:
        raise _refused()
    return line


def _matched(pattern: re.Pattern[bytes], line: bytes, at: int) -> re.Match[bytes]:
    found = pattern.match(line, at)
    if found is None:
        raise _refused()
    return found


def _date(found: re.Match[bytes]) -> datetime | None:
    """The instant in UTC; one outside `FIRST_YEAR`..`LAST_YEAR` (or at the calendar's
    edge, where it cannot be told in UTC) is unknown, None (review R9b-3)."""
    day, month, year, hour, minute, second, sign, zone_h, zone_m = found.groups()
    number = _MONTH.get(month.decode().lower())
    if number is None:
        raise _refused()
    offset = timedelta(hours=int(zone_h), minutes=int(zone_m))
    try:
        zone = timezone(-offset if sign == b"-" else offset)
        written = datetime(
            int(year), number, int(day), int(hour), int(minute), int(second), tzinfo=zone
        )
    except ValueError:
        raise _refused() from None
    try:
        instant = written.astimezone(UTC)
    except OverflowError:
        return None
    return instant if FIRST_YEAR <= instant.year <= LAST_YEAR else None


def _flags(found: re.Match[bytes]) -> tuple[str, ...]:
    words = found.group(1).split(b" ") if found.group(1) else []
    if len(words) > MAX_FLAGS or any(_FLAG.fullmatch(word) is None for word in words):
        raise _refused()
    return tuple(word.decode() for word in words)


def _body(line: bytes, at: int) -> tuple[int | bytes, int]:
    if (found := _LITERAL.match(line, at)) is not None:
        return int(found.group(1)), found.end()
    if (found := _NIL.match(line, at)) is not None:
        return b"", found.end()
    if (found := _QUOTED.match(line, at)) is not None:
        return re.sub(rb"\\([\"\\])", rb"\1", found.group(1)), found.end()
    raise _refused()


def fetch_prefix(line: bytes) -> Prefix:
    """One FETCH answer's line (the literal taken out), or `mail.protocol`."""
    _line(line)
    start = _START.match(line)
    if start is None:
        raise _refused()
    values: dict[bytes, object] = {}
    at = start.end()
    while True:
        name = _NAME.match(line, at)
        if name is None:
            raise _refused()
        word, at = name.group(0).upper(), name.end()
        if word in values:
            raise _refused()
        value: object
        if word in (b"UID", b"RFC822.SIZE"):
            found = _matched(_NUMBER, line, at)
            value, at = int(found.group(1)), found.end()
        elif word == b"FLAGS":
            found = _matched(_FLAGS, line, at)
            value, at = _flags(found), found.end()
        elif word == b"INTERNALDATE":
            found = _matched(_DATE, line, at)
            value, at = _date(found), found.end()
        elif word == b"BODY":
            value, at = _body(line, _matched(_SECTION, line, at).end())
        else:
            raise _refused()
        values[word] = value
        if line[at : at + 1] == b")" and at + 1 == len(line):
            break
        if line[at : at + 1] != b" ":
            raise _refused()
        at += 1
    uid = values.get(b"UID")
    if isinstance(uid, int) and not 0 < uid <= LARGEST_UID:
        raise _refused()
    return Prefix(
        uid=uid,  # type: ignore[arg-type]
        flags=values.get(b"FLAGS"),  # type: ignore[arg-type]
        size=values.get(b"RFC822.SIZE"),  # type: ignore[arg-type]
        internal_date=values.get(b"INTERNALDATE"),  # type: ignore[arg-type]
        body=values.get(b"BODY"),  # type: ignore[arg-type]
    )


type Answer = Sequence[bytes | tuple[bytes, bytes] | None]


def entries(data: Answer) -> list[Entry]:
    """`imaplib`'s FETCH data as entries: a tuple (the line up to a literal, the
    literal) is followed by the rest of its line; at most one literal per entry, of
    the size its line announced."""
    found: list[Entry] = []
    at = 0
    while at < len(data):
        item = data[at]
        at += 1
        if item is None:
            continue
        if isinstance(item, tuple):
            head, literal = item
            rest = data[at] if at < len(data) else b""
            if isinstance(rest, tuple):
                raise _refused()
            at += 1
            prefix = fetch_prefix(head + (rest or b""))
            if prefix.body != len(literal) or not isinstance(literal, bytes):
                raise _refused()
            found.append(Entry(prefix, literal))
            continue
        prefix = fetch_prefix(item)
        if isinstance(prefix.body, int):
            raise _refused()
        found.append(Entry(prefix, prefix.body))
    return found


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


def number(values: Sequence[bytes | tuple[bytes, bytes] | None] | None, *, largest: int) -> int:
    """The last of an `EXAMINE` answer's numbers (`EXISTS`, `UIDVALIDITY`, `UIDNEXT`)."""
    last = values[-1] if values else None
    if not isinstance(last, bytes) or re.fullmatch(rb"[0-9]{1,20}", last) is None:
        raise _refused()
    value = int(last)
    if value > largest:
        raise _refused()
    return value


def search_uids(data: Answer, low: int, high: int, *, most: int) -> list[int]:
    """The UIDs of `SEARCH` answers, each within `low`..`high`, at most `most`."""
    found: list[int] = []
    for item in data:
        if item is None or item == b"":
            continue
        if not isinstance(item, bytes):
            raise _refused()
        for word in item.split(b" "):
            if _UID.fullmatch(word) is None:
                raise _refused()
            uid = int(word)
            if not low <= uid <= high or len(found) >= most:
                raise _refused()
            found.append(uid)
    return found


def imap_date(day: date) -> str:
    return f"{day.day}-{MONTHS[day.month - 1]}-{day.year}"
