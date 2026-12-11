"""The inbox the IMAP stub serves (plan M11 Task 9b): mails given one by one
(`Box.put`) and, for huge inboxes, mails made up on demand for a range of UIDs
(`Box.counted`, a million as a counter without data). `UID SEARCH` and `UID FETCH`
are answered from here: `search` (UID ranges, `SINCE`, `TEXT`), `fetch` (the items the
client names, a partial `<0.N>` honoured). Nothing here protects the stub from a
client that asks for everything: the tests read the command log and say it never
does."""

import re
from dataclasses import dataclass, field
from datetime import UTC, date, datetime, timedelta

BASE = datetime(2026, 1, 1, tzinfo=UTC)
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
LISTED = (b"from", b"subject", b"date", b"message-id", b"content-type")


@dataclass
class Mail:
    raw: bytes
    internal: datetime = BASE
    flags: tuple[str, ...] = ()


def made_up(uid: int) -> Mail:
    raw = (
        b"From: Sender %d <s%d@example.test>\r\nSubject: Mail %d\r\n"
        b"Date: Thu, 1 Jan 2026 00:00:00 +0000\r\nMessage-ID: <m%d@example.test>\r\n"
        b"Content-Type: text/plain\r\n\r\nBody %d\r\n" % (uid, uid, uid, uid, uid)
    )
    return Mail(raw, BASE + timedelta(seconds=uid))


@dataclass
class Box:
    validity: int = 7
    mails: dict[int, Mail] = field(default_factory=dict)
    counted: range = range(0)
    uidnext: int | None = None  # else one past the highest UID

    def put(self, mail: Mail, uid: int | None = None) -> int:
        uid = uid or self.next_uid()
        self.mails[uid] = mail
        return uid

    def next_uid(self) -> int:
        highest = max([*self.mails, self.counted[-1] if self.counted else 0, 0])
        return highest + 1

    def exists(self) -> int:
        return len(self.mails) + len(self.counted)

    def get(self, uid: int) -> Mail | None:
        if uid in self.mails:
            return self.mails[uid]
        return made_up(uid) if uid in self.counted else None

    def uids_within(self, low: int, high: int) -> list[int]:
        found = {uid for uid in self.mails if low <= uid <= high}
        counted = self.counted
        if counted:
            start = max(low, counted.start)
            offset = (start - counted.start) % counted.step
            if offset:
                start += counted.step - offset
            found |= set(range(start, min(high + 1, counted.stop), counted.step))
        return sorted(found)


def uid_set(text: bytes, highest: int) -> list[tuple[int, int]]:
    """A UID set as ranges (`*` is the highest UID; `a:b` in either order)."""
    spans = []
    for part in text.split(b","):
        ends = [highest if end == b"*" else int(end) for end in part.split(b":")]
        spans.append((min(ends), max(ends)))
    return spans


def search(box: Box, words: list[bytes], text: bytes | None) -> list[int]:
    low, high, since = 1, 2**32, None
    at = 0
    while at < len(words):
        word = words[at].upper()
        if word == b"CHARSET":
            at += 2
            continue
        if word == b"UID":
            spans = uid_set(words[at + 1], box.next_uid() - 1)
            low, high = spans[0]
            at += 2
            continue
        if word == b"SINCE":
            day, month, year = words[at + 1].decode().split("-")
            since = date(int(year), MONTHS.index(month) + 1, int(day))
            at += 2
            continue
        if word == b"TEXT":
            at += 1
            continue
        raise ValueError(f"the stub does not search for {word!r}")
    found = []
    for uid in box.uids_within(low, high):
        mail = box.get(uid)
        assert mail is not None
        if since is not None and mail.internal.date() < since:
            continue
        if text is not None and text.lower() not in mail.raw.lower():
            continue
        found.append(uid)
    return found


def _fields(raw: bytes) -> bytes:
    head = raw.split(b"\r\n\r\n", 1)[0]
    kept, keep = [], False
    for line in head.split(b"\r\n"):
        if line[:1] in (b" ", b"\t"):
            if keep:
                kept.append(line)
            continue
        keep = line.split(b":", 1)[0].strip().lower() in LISTED
        if keep:
            kept.append(line)
    return b"\r\n".join(kept) + b"\r\n\r\n"


def internal_date(when: datetime) -> bytes:
    return when.strftime(f"%d-{MONTHS[when.month - 1]}-%Y %H:%M:%S +0000").encode()


_PARTIAL = re.compile(rb"<0\.([0-9]+)>")


def fetch_items(uid: int, mail: Mail, items: bytes) -> list[bytes | tuple[bytes, bytes]]:
    """The answer's items for one mail, a body as (name, data) for a literal."""
    found: list[bytes | tuple[bytes, bytes]] = []
    upper = items.upper()
    if b"UID" in upper.replace(b"BODY.PEEK", b""):
        found.append(b"UID %d" % uid)
    if b"FLAGS" in upper:
        found.append(b"FLAGS (" + " ".join(mail.flags).encode() + b")")
    if b"RFC822.SIZE" in upper:
        found.append(b"RFC822.SIZE %d" % len(mail.raw))
    if b"INTERNALDATE" in upper:
        found.append(b'INTERNALDATE "' + internal_date(mail.internal) + b'"')
    partial = _PARTIAL.search(items)
    origin = b"<0>" if partial else b""
    if b"HEADER.FIELDS" in upper:
        data = _fields(mail.raw)
        name = b"BODY[HEADER.FIELDS (FROM SUBJECT DATE MESSAGE-ID CONTENT-TYPE)]" + origin
    elif b"BODY.PEEK[]" in upper or b"BODY[]" in upper:
        data, name = mail.raw, b"BODY[]" + origin
    else:
        return found
    if partial:
        data = data[: int(partial.group(1))]
    found.append((name, data))
    return found
