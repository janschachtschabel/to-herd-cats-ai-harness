"""A mail as the system keeps it while it is shown (plan M11 decision 12): `read` over
its raw bytes, pure, never raising for the mail's sake.

- `prepass.check` runs first; a refused mail is read by its head alone
  (`headers.read_head`) and names the code.
- Then `email`'s parser with `policy.compat32` (`mime/parser.py`: fed in pieces, a
  body handed on in blocks; what it builds is the parser's own), the iterative
  walk of `parts.walk`, header fields through `headers` under their length limits.
- One text of the inline text parts (`bodies.shown`: joined in order, of alternatives
  the plain one unless it is blank), HTML as text (`core/html_text.to_text`: nothing of
  the markup comes out), at most `text_limit` characters (`truncated`). HTML itself
  never leaves.
- Every text through `text.clean`; every failure a code of `problems.CODES`.
- `complete=False` says the bytes are only the mail's first part (a fetch cut at
  `HERD_MAIL_TEXT_FETCH_BYTES`): `truncated`, and the attachments not complete.
"""

import re
from datetime import datetime
from email.message import Message
from typing import NamedTuple

from app.modules.mail.mime import bodies, headers, parser, parts, prepass, problems, text
from app.modules.mail.mime.headers import NOBODY, Address
from app.modules.mail.mime.parts import AttachmentInfo
from app.modules.mail.mime.raw import RAW

TEXT_LIMIT = 500_000

__all__ = ["RAW", "ReadMail", "head_only", "parse", "read"]


class ReadMail(NamedTuple):
    subject: str
    sender: Address
    reply_to: tuple[Address, ...]
    to: tuple[Address, ...]
    cc: tuple[Address, ...]
    date: datetime | None
    message_id: str | None
    in_reply_to: str | None
    references: tuple[str, ...]
    text: str
    truncated: bool
    from_html: bool
    attachments: tuple[AttachmentInfo, ...]
    attachments_complete: bool
    problems: tuple[str, ...]
    automatic: bool = False  # an automatic reply or a bounce (`_automatic`)


def parse(raw: bytes) -> Message:
    """`email`'s parser over `raw` (`mime/parser.py`; call only after `prepass.check`)."""
    return parser.parse(raw)


def read(raw: bytes, *, text_limit: int = TEXT_LIMIT, complete: bool = True) -> ReadMail:
    try:
        prepass.check(raw)
    except problems.TooCostly as refused:
        return head_only(raw, refused.code)
    try:
        root = parse(raw)
        return _read(root, text_limit=text_limit, complete=complete)
    except MemoryError:
        raise
    except Exception:  # noqa: BLE001 (the parser's or walk's failure is a code, never text)
        return head_only(raw, problems.UNREADABLE)


def head_only(raw: bytes, code: str) -> ReadMail:
    """What a list would show of a mail that cannot be read whole, and what it replies
    to (the intake finds a reply's ticket by it, task 15b)."""
    said = ("subject", "from", "date", "message-id", "in-reply-to", "references")
    found = headers.fields_of(raw, (*said, "auto-submitted", "content-type"))
    subject, _ = headers.header_text(found.get("subject"), headers.MAX_SUBJECT)
    senders, _ = headers.addresses(found.get("from"))
    ids = headers.message_ids(found.get("message-id"))
    replied = headers.message_ids(found.get("in-reply-to"))
    return ReadMail(
        subject=subject,
        sender=senders[0] if senders else NOBODY,
        reply_to=(),
        to=(),
        cc=(),
        date=headers.date_of(found.get("date")),
        message_id=ids[0] if ids else None,
        in_reply_to=replied[0] if replied else None,
        references=headers.message_ids(found.get("references")),
        text="",
        truncated=True,
        from_html=False,
        attachments=(),
        attachments_complete=False,
        problems=(code,),
        automatic=_automatic(found.get("auto-submitted"), found.get("content-type")),
    )


def _automatic(auto_submitted: str | None, content_type: str | None) -> bool:
    """Whether nobody wrote the mail but a machine answering one: an absence notice
    (RFC 3834 `auto-replied`) or a report on a delivery (`multipart/report`). What a
    system sends on its own (`auto-generated`, an alert) is a mail like any other."""
    return _word(auto_submitted) == "auto-replied" or _word(content_type) == "multipart/report"


def _word(value: str | None) -> str:
    """A field's value without its parameters and comments (`auto-replied (vacation)`)."""
    return re.sub(r"\([^()]*\)", " ", value or "").split(";")[0].strip().lower()


def _field(root: Message, name: str) -> str | None:
    value = root.get(name)
    return headers.unfold(text.unescape(value)) if isinstance(value, str) else None


def _read(root: Message, *, text_limit: int, complete: bool) -> ReadMail:
    found: set[str] = set()

    def people(name: str) -> tuple[Address, ...]:
        listed = headers.listed(_field(root, name), limit=headers.MAX_LIST_FIELD)
        if not listed.readable:
            found.add(problems.HEADER_INVALID)
        if listed.limited:
            found.add(problems.HEADER_LIMIT)
        return listed.addresses

    def ids(name: str) -> tuple[str, ...]:
        kept, limited = headers.ids_of(_field(root, name), limit=headers.MAX_LIST_FIELD)
        if limited:
            found.add(problems.HEADER_LIMIT)
        return kept

    subject, known = headers.header_text(_field(root, "subject"), headers.MAX_SUBJECT)
    senders = people("from")
    if not senders:
        found.add(problems.HEADER_INVALID)
    walked = parts.walk(root)
    found |= walked.problems
    body, truncated, from_html, known_body = bodies.shown(walked.texts, text_limit)
    if not (known and known_body):
        found.add(problems.CHARSET_UNKNOWN)
    own = headers.message_ids(_field(root, "message-id"))
    replied = headers.message_ids(_field(root, "in-reply-to"), limit=headers.MAX_LIST_FIELD)
    references = ids("references")
    return ReadMail(
        subject=subject,
        sender=senders[0] if senders else NOBODY,
        reply_to=people("reply-to"),
        to=people("to"),
        cc=people("cc"),
        date=headers.date_of(_field(root, "date")),
        message_id=own[0] if own else None,
        in_reply_to=replied[0] if replied else None,
        references=references,
        text=body,
        truncated=truncated or not complete,
        from_html=from_html,
        attachments=tuple(info for info, _ in walked.attachments),
        attachments_complete=walked.complete and complete,
        problems=tuple(sorted(found)),
        automatic=_automatic(_field(root, "auto-submitted"), _field(root, "content-type")),
    )
