"""The parts of a parsed mail (plan M11 decision 13 (3)): one iterative walk (no
recursion) that finds the text part, the HTML part and the attachments, within
`MAX_NESTING`, `MAX_PARTS` and `MAX_ATTACHMENTS`. Pure.

A part is an attachment when it says so, names a file, is not text, or is text other
than plain or HTML; `message/*` counts as one attachment and is not walked into
(archives are never opened either). Attachments are numbered in walk order, so the
index `attachment_bounded` takes finds the same part.
"""

from dataclasses import dataclass
from email.message import Message
from typing import NamedTuple

from app.modules.mail.mime import headers, problems, text

MAX_NESTING = 10
MAX_PARTS = 200
MAX_ATTACHMENTS = 100
MAX_FILENAME = 255
MAX_MIME = 127


@dataclass(frozen=True, slots=True)
class AttachmentInfo:
    index: int
    filename: str
    mime: str
    size: int


class Walked(NamedTuple):
    text_part: Message | None
    html_part: Message | None
    attachments: tuple[tuple[AttachmentInfo, Message], ...]
    complete: bool
    problems: frozenset[str]


def walk(root: Message) -> Walked:
    text_part: Message | None = None
    html_part: Message | None = None
    attachments: list[tuple[AttachmentInfo, Message]] = []
    found: set[str] = set()
    complete = True
    seen = 0
    pending: list[tuple[Message, int]] = [(root, 0)]
    while pending:
        part, depth = pending.pop()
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
            pending.extend(
                (child, depth + 1) for child in reversed(children) if isinstance(child, Message)
            )
            continue
        kind = part.get_content_type()
        if not is_attachment(part, kind):
            if kind == "text/plain" and text_part is None:
                text_part = part
            elif kind == "text/html" and html_part is None:
                html_part = part
            continue
        if len(attachments) >= MAX_ATTACHMENTS:
            found.add(problems.PART_LIMIT)
            complete = False
            continue
        info = AttachmentInfo(len(attachments), filename(part), mime_of(kind), len(content(part)))
        attachments.append((info, part))
    return Walked(text_part, html_part, tuple(attachments), complete, frozenset(found))


def is_attachment(part: Message, kind: str) -> bool:
    if kind not in ("text/plain", "text/html"):
        return True
    disposition = (part.get("content-disposition") or "").split(";", 1)[0]
    return disposition.strip().lower() == "attachment" or bool(_raw_filename(part))


def content(part: Message) -> bytes:
    """A part's bytes as they were sent (transfer encoding undone); a message as its
    bytes."""
    if part.get_content_maintype() == "message" and part.is_multipart():
        inner = part.get_payload()
        if isinstance(inner, list) and inner and isinstance(inner[0], Message):
            try:
                return inner[0].as_bytes()
            except Exception:  # noqa: BLE001 (what cannot be written again is empty)
                return b""
        return b""
    data = part.get_payload(decode=True)
    return data if isinstance(data, bytes) else b""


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
