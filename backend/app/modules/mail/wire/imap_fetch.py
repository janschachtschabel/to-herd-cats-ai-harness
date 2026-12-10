"""Reading the inbox over IMAP, in the pool's thread, on a signed-in client (plan M11
decisions 11 and 13). Nothing here changes the mailbox: the inbox is opened with
`EXAMINE` (read-only) and every body is asked for as `BODY.PEEK` (no `\\Seen`).
Every command's answer is read within its own byte bound (`BoundedIMAP4.bounded`);
a literal larger than asked is refused before it is read.

- `inbox`: `EXAMINE INBOX` and its numbers (`UIDVALIDITY`, `UIDNEXT`, `EXISTS`).
- `uids_between`: `UID SEARCH UID <low>:<high>`, never `SEARCH ALL`.
- `heads`: one `UID FETCH` of at most `PAGE` UIDs for the four items and the five
  header fields, each head cut at `HEAD_BYTES` (`<0.16384>`), the whole answer at most
  `LISTING_BYTES`; the heads are read by `headers.read_head` (no `ENVELOPE`, no
  `BODYSTRUCTURE`).
- `text`: the first `max_bytes` of one mail (`BODY.PEEK[]<0.N>`); complete when the
  server gave fewer bytes than asked, or as many as RFC822.SIZE says.
- `spool`: one whole mail into a file, never held in memory.
"""

from datetime import datetime
from typing import IO, Any, NamedTuple

from app.modules.mail import remote_ids
from app.modules.mail.mime.headers import read_head
from app.modules.mail.provider import (
    PROTOCOL,
    TOO_LARGE,
    Fetched,
    Listed,
    MailFailed,
    Missing,
)
from app.modules.mail.wire.imap_lines import (
    LARGEST_UID,
    Entry,
    entries,
    fetch_prefix,
    number,
    search_uids,
)
from app.modules.mail.wire.imap_session import BoundedIMAP4, examine_inbox

PAGE = 50
HEAD_BYTES = 16 * 1024
LISTING_BYTES = 1024 * 1024
EXAMINE_BYTES = 16 * 1024  # the answer to EXAMINE: a few lines
LINE_BYTES = 4 * 1024  # an answer of one short line (a size, a date)
UID_BYTES = 11  # one UID and its blank in a SEARCH answer
FIELDS = "FROM SUBJECT DATE MESSAGE-ID CONTENT-TYPE"
HEAD_ITEMS = (
    f"(UID FLAGS RFC822.SIZE INTERNALDATE BODY.PEEK[HEADER.FIELDS ({FIELDS})]<0.{HEAD_BYTES}>)"
)


class Inbox(NamedTuple):
    validity: int
    uidnext: int  # the UID the next mail will have; every UID is below it
    exists: int


def answer(
    client: BoundedIMAP4, *args: str, literal: bytes | None = None, gone: bool = False
) -> list[Any]:
    """One `UID` command's data; anything but OK is `mail.protocol` (`imaplib`
    raises for BAD itself), or with `gone` a NO is the one mail not being there (some
    servers answer a FETCH of an expunged UID so)."""
    client.literal = literal  # type: ignore[assignment]  # imaplib sends bytes as they are
    typ, data = client.uid(*args)
    if typ == "NO" and gone:
        raise Missing()
    if typ != "OK":
        raise MailFailed(PROTOCOL)
    return list(data)


def inbox(client: BoundedIMAP4) -> Inbox:
    with client.bounded(EXAMINE_BYTES, literal=0):
        examine_inbox(client)
    found = client.untagged_responses
    validity = number(found.get("UIDVALIDITY"), largest=LARGEST_UID)
    uidnext = number(found.get("UIDNEXT"), largest=LARGEST_UID)
    exists = number(found.get("EXISTS"), largest=LARGEST_UID)
    if validity == 0 or uidnext == 0:
        raise MailFailed(PROTOCOL)
    return Inbox(validity, uidnext, exists)


def window_bytes(width: int) -> int:
    return UID_BYTES * width + LINE_BYTES


def uids_between(client: BoundedIMAP4, low: int, high: int) -> list[int]:
    """The UIDs from `low` to `high`, ascending."""
    width = high - low + 1
    with client.bounded(window_bytes(width), literal=0):
        data = answer(client, "SEARCH", "UID", f"{low}:{high}")
    return sorted(search_uids(data, low, high, most=width))


def _uid_list(uids: list[int]) -> str:
    return ",".join(str(uid) for uid in uids)


def heads(client: BoundedIMAP4, validity: int, uids: list[int]) -> list[Listed]:
    """The list entries of `uids` (at most `PAGE`), in their order; a mail gone
    meanwhile is left out."""
    if not uids:
        return []
    if len(uids) > PAGE:
        raise ValueError("a page holds at most 50 mails")
    with client.bounded(LISTING_BYTES, literal=HEAD_BYTES):
        data = answer(client, "FETCH", _uid_list(uids), HEAD_ITEMS)
    wanted = set(uids)
    found: dict[int, Listed] = {}
    for entry in entries(data):
        uid = entry.prefix.uid
        if uid not in wanted or entry.body is None:
            continue
        if uid in found:
            raise MailFailed(PROTOCOL)
        found[uid] = _listed(validity, uid, entry)
    return [found[uid] for uid in uids if uid in found]


def _listed(validity: int, uid: int, entry: Entry) -> Listed:
    prefix = entry.prefix
    if prefix.size is None or prefix.internal_date is None or prefix.flags is None:
        raise MailFailed(PROTOCOL)
    assert entry.body is not None
    return Listed(
        remote_id=remote_ids.imap_id(validity, uid),
        head=read_head(entry.body),
        size=prefix.size,
        seen=any(flag.lower() == "\\seen" for flag in prefix.flags),
        date=prefix.internal_date,
    )


def _one(data: list[Any], uid: int, *, body: bool) -> Entry:
    found = [
        entry
        for entry in entries(data)
        if entry.prefix.uid == uid and (entry.body is not None or not body)
    ]
    if not found:
        raise Missing()
    if len(found) > 1 or found[0].prefix.size is None:
        raise MailFailed(PROTOCOL)
    return found[0]


def _held(box: Inbox, remote: tuple[int, int]) -> int:
    validity, uid = remote
    if validity != box.validity:
        raise Missing()
    return uid


def text(client: BoundedIMAP4, remote: tuple[int, int], max_bytes: int) -> Fetched:
    uid = _held(inbox(client), remote)
    with client.bounded(max_bytes + LINE_BYTES, literal=max_bytes):
        data = answer(
            client, "FETCH", str(uid), f"(UID RFC822.SIZE BODY.PEEK[]<0.{max_bytes}>)", gone=True
        )
    entry = _one(data, uid, body=True)
    raw, size = entry.body or b"", entry.prefix.size or 0
    # Fewer bytes than asked for is all there is, whatever RFC822.SIZE (an estimate on
    # some servers) says (review R9b-4).
    return Fetched(raw=raw, complete=len(raw) < max_bytes or size <= len(raw), size=size)


def internal_date(client: BoundedIMAP4, uid: int) -> datetime | None:
    """When one mail arrived; None if it is gone."""
    with client.bounded(LINE_BYTES, literal=0):
        data = answer(client, "FETCH", str(uid), "(UID INTERNALDATE)")
    found = [entry for entry in entries(data) if entry.prefix.uid == uid]
    if len(found) > 1 or (found and found[0].prefix.internal_date is None):
        raise MailFailed(PROTOCOL)
    return found[0].prefix.internal_date if found else None


def spool(client: BoundedIMAP4, remote: tuple[int, int], file: IO[bytes], max_bytes: int) -> int:
    """The whole mail into `file`; beyond `max_bytes` `mail.too_large` before a byte
    of it is asked for. On any failure the file holds nothing usable."""
    uid = _held(inbox(client), remote)
    with client.bounded(LINE_BYTES, literal=0):
        data = answer(client, "FETCH", str(uid), "(UID RFC822.SIZE)", gone=True)
    size = _one(data, uid, body=False).prefix.size or 0
    if size > max_bytes:
        raise MailFailed(TOO_LARGE)
    with client.bounded(max_bytes + LINE_BYTES, literal=max_bytes), client.spooling(file):
        data = answer(client, "FETCH", str(uid), "(UID BODY.PEEK[])", gone=True)
    return _spooled(data, uid, client.spooled)


def _spooled(data: list[Any], uid: int, written: int) -> int:
    """The one literal went into the file: its line must name this mail and the bytes
    written (the rest of the line follows the literal, as `entries` reads it)."""
    at = [index for index, item in enumerate(data) if isinstance(item, tuple)]
    if len(at) != 1:
        raise MailFailed(PROTOCOL)
    head = data[at[0]][0]
    rest = data[at[0] + 1] if at[0] + 1 < len(data) else b""
    prefix = fetch_prefix(head + (rest if isinstance(rest, bytes) else b""))
    if prefix.uid != uid or prefix.body != written:
        raise MailFailed(PROTOCOL)
    return written
