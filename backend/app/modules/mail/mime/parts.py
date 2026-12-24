"""The parts of a parsed mail (plan M11 decision 13 (3)): one iterative walk (no
recursion) that finds the inline text parts (`Texts`: plain and HTML, grouped as their
containers group them; `bodies.py` makes one text of them) and the attachments, within
`MAX_NESTING`, `MAX_PARTS` and `MAX_ATTACHMENTS`. Pure.

A part is an attachment when it says so, names a file, is not text, or is text other
than plain or HTML; `message/*` counts as one attachment and is not walked into
(archives are never opened either); a `multipart/*` part without parts is nothing
(review M11 R12-3: a head alone lists no attachment). Attachments are numbered in
walk order, so the index `attachment_bounded` takes finds the same part. An attached message is
measured and written from the parts the parser kept, as they were sent (`pieces`:
header lines as stored, never folded again; review R8-4).
"""

import re
from dataclasses import dataclass, field
from email.message import Message
from typing import NamedTuple

from app.modules.mail.mime import headers, problems, text

MAX_NESTING = 10
MAX_PARTS = 200
MAX_ATTACHMENTS = 100
MAX_FILENAME = 255
MAX_MIME = 127
_OTHER = re.compile("[^\x00-\x7f\udc80-\udcff]")  # a character the parser never reads


@dataclass(frozen=True, slots=True)
class AttachmentInfo:
    index: int
    filename: str
    mime: str
    size: int


@dataclass(slots=True)
class Texts:
    """The inline text parts of one container, in order; `alternative`: versions of one
    text (`multipart/alternative`), else parts that belong together."""

    alternative: bool = False
    items: "list[Message | Texts]" = field(default_factory=list)


class Walked(NamedTuple):
    texts: Texts
    attachments: tuple[tuple[AttachmentInfo, Message], ...]
    complete: bool
    problems: frozenset[str]


def walk(root: Message) -> Walked:
    texts = Texts()
    attachments: list[tuple[AttachmentInfo, Message]] = []
    found: set[str] = set()
    complete = True
    seen = 0
    pending: list[tuple[Message, int, Texts]] = [(root, 0, texts)]
    while pending:
        part, depth, group = pending.pop()
        seen += 1
        if seen > MAX_PARTS:
            found.add(problems.PART_LIMIT)
            complete = False
            break
        main = part.get_content_maintype()
        if main == "multipart" and part.is_multipart():
            if depth >= MAX_NESTING:
                found.add(problems.PART_LIMIT)
                complete = False
                continue
            children = part.get_payload()
            assert isinstance(children, list)
            inner = Texts(alternative=part.get_content_subtype() == "alternative")
            group.items.append(inner)
            pending.extend(
                (child, depth + 1, inner)
                for child in reversed(children)
                if isinstance(child, Message)
            )
            continue
        if main == "multipart":
            # A container that holds no parts (a mail read by its head alone or cut
            # before its first part, or a broken one) is never an attachment (R12-3).
            continue
        kind = part.get_content_type()
        if not is_attachment(part, kind):
            group.items.append(part)
            continue
        if len(attachments) >= MAX_ATTACHMENTS:
            found.add(problems.PART_LIMIT)
            complete = False
            continue
        info = AttachmentInfo(len(attachments), filename(part), mime_of(kind), size_of(part))
        attachments.append((info, part))
    return Walked(texts, tuple(attachments), complete, frozenset(found))


def is_attachment(part: Message, kind: str) -> bool:
    if kind not in ("text/plain", "text/html"):
        return True
    disposition = (part.get("content-disposition") or "").split(";", 1)[0]
    return disposition.strip().lower() == "attachment" or bool(_raw_filename(part))


def content(part: Message) -> bytes:
    """A part's bytes as they were sent (transfer encoding undone); a message as its
    text (`pieces`)."""
    if _is_message(part):
        return b"".join(_bytes(piece) for piece in pieces(part))
    data = part.get_payload(decode=True)
    return data if isinstance(data, bytes) else b""


def size_of(part: Message) -> int:
    """`len(content(part))`, an attached message measured piece by piece (never
    joined whole)."""
    if _is_message(part):
        return sum(_size(piece) for piece in pieces(part))
    return len(content(part))


def pieces(part: Message) -> list[str]:
    """The text of an attached message, in order, as `email.generator` lays it out
    but with every header as the parser stored it: one walk without recursion, a
    piece per header, body, boundary line, preamble and epilogue."""
    found: list[str] = []
    pending: list[Message | str] = list(reversed(_inner(part)))
    while pending:
        item = pending.pop()
        if isinstance(item, str):
            found.append(item)
            continue
        found.extend(f"{name}: {value}\r\n" for name, value in item.raw_items())
        found.append("\r\n")
        pending.extend(reversed(_body(item)))
    return found


def _is_message(part: Message) -> bool:
    return part.get_content_maintype() == "message" and part.is_multipart()


def _inner(part: Message) -> list[Message | str]:
    payload = part.get_payload()
    return (
        [child for child in payload if isinstance(child, Message)]
        if isinstance(payload, list)
        else []
    )


def _body(message: Message) -> list[Message | str]:
    """A message's body as the parser stored it: a text as read (8-bit bytes as
    surrogates, never `get_payload()`'s text in the part's charset; review RC8-1)."""
    stored = message._payload  # type: ignore[attr-defined]  # noqa: SLF001
    if isinstance(stored, str):
        return [stored]
    payload = message.get_payload()
    if not isinstance(payload, list):
        return []
    children = [child for child in payload if isinstance(child, Message)]
    boundary = message.get_boundary() if message.get_content_maintype() == "multipart" else None
    if boundary is None:
        return list(children)
    laid: list[Message | str] = []
    if message.preamble is not None:
        laid.append(message.preamble + "\r\n")
    for number, child in enumerate(children):
        laid += [("\r\n" if number else "") + f"--{boundary}\r\n", child]
    laid.append(f"\r\n--{boundary}--\r\n")
    if message.epilogue is not None:
        laid.append(message.epilogue)
    return laid


def _size(piece: str) -> int:
    """`len(_bytes(piece))`: a piece in ASCII and surrogates, what the parser read, is
    a byte a character."""
    return len(piece) if _as_read(piece) else len(_bytes(piece))


def _as_read(piece: str) -> bool:
    return piece.isascii() or not _OTHER.search(piece)


def _bytes(piece: str) -> bytes:
    """A piece's bytes: what the parser read comes back as it was (8-bit bytes kept
    as surrogates); anything else, a decoded RFC 2231 boundary, as UTF-8."""
    try:
        return piece.encode("utf-8", "surrogateescape")
    except UnicodeEncodeError:
        return piece.encode("utf-8", "replace")


def body_text(part: Message) -> tuple[str, bool]:
    """A text part as text (its charset only through `text.codec`)."""
    charset = part.get_param("charset")
    if isinstance(charset, tuple):  # RFC 2231: (charset, language, value)
        charset = charset[2]
    return text.decode(content(part), charset if isinstance(charset, str) else None)


def filename(part: Message) -> str:
    raw = _raw_filename(part)
    if raw is None:
        return ""
    if isinstance(raw, tuple):  # RFC 2231: (charset, language, value)
        charset, _, value = raw
        decoded, _ = text.decode(value.encode("latin-1", "replace"), charset or "us-ascii")
        return text.clean(decoded, header=True)[:MAX_FILENAME]
    shown, _ = headers.header_text(text.unescape(raw), MAX_FILENAME)
    return shown


def _raw_filename(part: Message) -> str | tuple[str, str, str] | None:
    for name, header in (("filename", "content-disposition"), ("name", "content-type")):
        value = part.get_param(name, header=header)
        if value:
            return value  # type: ignore[return-value]
    return None


def mime_of(kind: str) -> str:
    return text.clean(kind, header=True)[:MAX_MIME]
