"""Header fields of a mail (plan M11 decisions 12 and 13): a bounded reader of a mail's
head for lists (`read_head`, in the process: no parser of `email` runs over the
bytes) and the field readers `reading.read` shares. Pure, never raises for the
mail's sake.

- Each field is read up to `MAX_FIELD` characters (by `read`, the address fields and
  `References`/`In-Reply-To` up to `MAX_LIST_FIELD`: the first `MAX_ADDRESSES` of a
  field and the last `MAX_IDS` ids are kept, review deviation 8); RFC 2047 words are found by a
  linear pattern and each decoded alone by `email.header.decode_header`; their
  charsets only through `text.codec`.
- Addresses are parsed before any word is decoded (a name's words never become an
  address) by `email.utils.getaddresses(strict=True)`, one address at a time
  (`address_chunks`: never a whole field, never a group); a sender always has her
  address, never only a name (`Address.shown`). A name the RFC wants quoted and that is
  not (`a@b.example <a@b.example>`, `Meier, Eva <…>`) is read by `loose_address.py`.
"""

import email.header
import email.utils
import re
from datetime import UTC, datetime
from typing import NamedTuple

from app.modules.mail.mime import address_chunks, loose_address, text

MAX_FIELD = 10_000  # characters of one field that are read
MAX_LIST_FIELD = 100_000  # `read`: To, Cc, Reply-To, From, References, In-Reply-To
MAX_HEAD_SCAN = 256 * 1024  # bytes of a head `read_head` looks at
MAX_NAME = 200
MAX_ADDRESS = 320
MAX_ADDRESSES = address_chunks.MAX_CHUNKS  # of one field; more are left out
MAX_SUBJECT = 1_000
MAX_PARENS = 100  # comments nest by recursion in `email.utils`: beyond, unread
MAX_IDS = 20
MAX_ID = 250  # characters of one `<id>`, brackets included: a longer one is left out

LISTED = ("subject", "from", "date", "message-id", "content-type")
_FIELD = re.compile(rb"([!-9;-~]+):")  # a field's name (RFC 5322: printable, no colon)
_WORD = re.compile(r"=\?([^?\s]{1,40})\?([bBqQ])\?([^?\s]*)\?=")
_BETWEEN_WORDS = re.compile(r"\s+")
_MESSAGE_ID = re.compile(rf"<([^<>\s]{{1,{MAX_ID - 2}}})>")
_FOLD = re.compile(r"\r?\n(?=[ \t])")


class Address(NamedTuple):
    name: str
    address: str

    def shown(self) -> str:
        """How a person sees her: always with the address."""
        if self.name and self.address:
            return f"{self.name} <{self.address}>"
        return self.address or self.name


NOBODY = Address("", "")


class Head(NamedTuple):
    subject: str
    sender: Address
    date: datetime | None
    message_id: str | None
    content_type: str
    has_attachments: bool


def fields_of(raw: bytes, wanted: tuple[str, ...]) -> dict[str, str]:
    """The first of each `wanted` field in `raw`'s head (unfolded, at most `MAX_FIELD`
    characters, 8-bit bytes as UTF-8)."""
    head = raw[:MAX_HEAD_SCAN]
    found: dict[str, list[bytes]] = {}
    current: list[bytes] | None = None
    size = 0
    for line in head.splitlines():
        if not line:
            break
        if line[:1] in (b" ", b"\t"):
            if current is not None and size < MAX_FIELD:
                current.append(line)
                size += len(line)
            continue
        current = None
        match = _FIELD.match(line)
        if match is None:
            break
        name = match.group(1).decode("ascii").lower()
        if name in wanted and name not in found:
            current = found[name] = [line[match.end() :]]
            size = len(current[0])
    return {
        name: text.unescape(b"".join(parts).decode("ascii", "surrogateescape"))[:MAX_FIELD]
        for name, parts in found.items()
    }


def unfold(value: str) -> str:
    """A field as one line (RFC 5322 2.2.3: a line break before white space goes)."""
    return _FOLD.sub("", value)


def words(value: str) -> tuple[str, bool]:
    """`value` with its RFC 2047 words decoded (whitespace between two words goes);
    False when a word's charset is unknown."""
    value = value[:MAX_FIELD]
    known = True
    out: list[str] = []
    last = 0
    previous_word = False
    for match in _WORD.finditer(value):
        between = value[last : match.start()]
        if not (previous_word and _BETWEEN_WORDS.fullmatch(between)):
            out.append(between)
        decoded, word_known = _word(match.group(0), match.group(1))
        known = known and word_known
        out.append(decoded)
        last = match.end()
        previous_word = True
    out.append(value[last:])
    return "".join(out), known


def _word(word: str, charset: str) -> tuple[str, bool]:
    try:
        ((data, _),) = email.header.decode_header(word)
    except Exception:  # noqa: BLE001 (a broken word stays as written)
        return word, True
    if isinstance(data, str):
        return data, True
    return text.decode(data, charset.split("*", 1)[0])


def header_text(value: str | None, limit: int) -> tuple[str, bool]:
    if not value:
        return "", True
    decoded, known = words(value)
    return text.clean(decoded, header=True)[:limit], known


class Listed(NamedTuple):
    """A field's addresses; `readable` False when it holds something that does not
    read as addresses, `limited` when addresses beyond `MAX_ADDRESSES` were left out."""

    addresses: tuple[Address, ...]
    readable: bool
    limited: bool


def listed(value: str | None, *, limit: int = MAX_FIELD) -> Listed:
    """The addresses of a field's first `limit` characters, each with its decoded name
    (the first `MAX_ADDRESSES`): the field cut into one piece per address
    (`address_chunks`, review RC8-2), each piece parsed alone."""
    if not value or not value.strip():
        return Listed((), True, False)
    value = value[:limit]
    if value.count("(") > MAX_PARENS:
        return Listed((), False, False)
    cut = address_chunks.chunks(value)
    found: list[Address] = []
    before: list[str] = []  # the first parts of a name whose commas are not quoted
    for piece in cut.pieces:
        read = _strict(piece)
        if read is None and not cut.grouped:
            read = loose_address.split(piece)
            if read is None and loose_address.is_name(piece):
                before.append(piece)
                continue
        if read is None or (before and not piece.endswith(">")):
            return Listed(tuple(found), False, False)
        name, address = read
        shown, _ = header_text(", ".join([*before, name]) if before else name, MAX_NAME)
        found.append(Address(shown, address))
        before = []
    if before:  # a name that no address follows
        return Listed(tuple(found), False, False)
    return Listed(tuple(found), not cut.oversized, cut.more)


def _strict(piece: str) -> tuple[str, str] | None:
    """The name (its words not decoded yet) and the address of a piece that holds exactly
    one by the RFC."""
    try:
        pairs = email.utils.getaddresses([piece], strict=True)
    except Exception:  # noqa: BLE001 (RecursionError and the like: unread)
        return None
    if len(pairs) != 1:
        return None
    ((name, address),) = pairs
    cleaned = text.clean(address, header=True)
    if not cleaned or " " in cleaned or len(cleaned) > MAX_ADDRESS or "@" not in cleaned:
        return None
    return name, cleaned


def addresses(value: str | None) -> tuple[tuple[Address, ...], bool]:
    """`listed` of a field's first `MAX_FIELD` characters: its addresses, and False when
    it does not read as addresses."""
    found = listed(value)
    return found.addresses, found.readable


FIRST_YEAR, LAST_YEAR = 1970, 2399  # a mail's date outside them is unknown (R14-1)


def date_of(value: str | None) -> datetime | None:
    """The `Date` field as an aware instant, or None: unreadable, or an instant whose UTC
    form overflows or lies outside `FIRST_YEAR`–`LAST_YEAR` (every reader, the quote
    lines and the intake included, may convert it to UTC)."""
    if not value:
        return None
    try:
        moment = email.utils.parsedate_to_datetime(value[:200])
    except Exception:  # noqa: BLE001 (any date that does not read is none)
        return None
    moment = moment if moment.tzinfo else moment.replace(tzinfo=UTC)
    try:
        year = moment.astimezone(UTC).year
    except (OverflowError, ValueError):
        return None  # its UTC instant lies beyond what a datetime holds (review R14-1)
    return moment if FIRST_YEAR <= year <= LAST_YEAR else None


def message_ids(value: str | None, *, limit: int = MAX_FIELD) -> tuple[str, ...]:
    """The `<id>`s of a field's first `limit` characters (`References`: the last
    `MAX_IDS`)."""
    return ids_of(value, limit=limit)[0]


def ids_of(value: str | None, *, limit: int = MAX_FIELD) -> tuple[tuple[str, ...], bool]:
    """`message_ids`, and True when ids beyond the last `MAX_IDS` were left out."""
    if not value:
        return (), False
    found = [f"<{text.clean(m, header=True)}>" for m in _MESSAGE_ID.findall(value[:limit])]
    return tuple(found[-MAX_IDS:]), len(found) > MAX_IDS


def content_type(value: str | None) -> str:
    if not value:
        return "text/plain"
    kind = text.clean(value.split(";", 1)[0], header=True).lower()
    return kind[:127] if kind.count("/") == 1 and " " not in kind else "text/plain"


def has_attachments(kind: str) -> bool:
    """From the outermost content type alone (decision 13: no BODYSTRUCTURE)."""
    main = kind.split("/", 1)[0]
    return kind in ("multipart/mixed", "multipart/report") or main not in ("text", "multipart")


def read_head(raw: bytes) -> Head:
    """The five fields a list shows, from a mail's head (or its first bytes)."""
    found = fields_of(raw, LISTED)
    subject, _ = header_text(found.get("subject"), MAX_SUBJECT)
    senders, _ = addresses(found.get("from"))
    ids = message_ids(found.get("message-id"))
    kind = content_type(found.get("content-type"))
    return Head(
        subject=subject,
        sender=senders[0] if senders else NOBODY,
        date=date_of(found.get("date")),
        message_id=ids[0] if ids else None,
        content_type=kind,
        has_attachments=has_attachments(kind),
    )
