"""What the inbox routes answer (plan M11 decisions 12 and 13, task 12): text only.
Senders always with their address (`name` may be empty); a mail's text is plain text
(an HTML-only mail made text by `core/html_text.to_text`: `from_html`); nothing of a
mail is ever markup or fetched later. Codes in `problems` are `mail.*` words
(`mime/problems.CODES`), never a byte of the mail."""

from datetime import datetime

from pydantic import BaseModel

from app.modules.mail.mime.headers import Address
from app.modules.mail.mime.parts import AttachmentInfo
from app.modules.mail.mime.reading import ReadMail
from app.modules.mail.provider import Listed


class MailAddressOut(BaseModel):
    name: str
    address: str

    @classmethod
    def of(cls, found: Address) -> "MailAddressOut":
        return cls(name=found.name, address=found.address)


class ListedMailOut(BaseModel):
    """One mail of a list: `date` from its Date field, `received_at` when the server
    took it (null when unknown); `size` in bytes as the server says."""

    remote_id: str
    subject: str
    sender: MailAddressOut
    date: datetime | None
    received_at: datetime | None
    size: int
    seen: bool
    has_attachments: bool

    @classmethod
    def of(cls, listed: Listed) -> "ListedMailOut":
        head = listed.head
        return cls(
            remote_id=listed.remote_id,
            subject=head.subject,
            sender=MailAddressOut.of(head.sender),
            date=head.date,
            received_at=listed.date,
            size=listed.size,
            seen=listed.seen,
            has_attachments=head.has_attachments,
        )


class MailPageOut(BaseModel):
    items: list[ListedMailOut]
    next_cursor: str | None = None


class MailAttachmentOut(BaseModel):
    """`index` names it for the download (0 to 99); `size` decoded, in bytes."""

    index: int
    filename: str
    mime: str
    size: int

    @classmethod
    def of(cls, info: AttachmentInfo) -> "MailAttachmentOut":
        return cls(index=info.index, filename=info.filename, mime=info.mime, size=info.size)


class MailOut(BaseModel):
    """A mail as text. `truncated`: the text is not all of it (the mail was larger than
    what is fetched to show it, or its text longer than shown); `attachments_complete`
    false: more attachments may exist than are listed. `problems`: what was left out,
    by code (`mail.too_large`: only the head is shown)."""

    remote_id: str
    subject: str
    sender: MailAddressOut
    reply_to: list[MailAddressOut]
    to: list[MailAddressOut]
    cc: list[MailAddressOut]
    date: datetime | None
    message_id: str | None
    in_reply_to: str | None
    references: list[str]
    text: str
    truncated: bool
    from_html: bool
    attachments: list[MailAttachmentOut]
    attachments_complete: bool
    problems: list[str]

    @classmethod
    def of(cls, remote_id: str, mail: ReadMail) -> "MailOut":
        people = MailAddressOut.of
        return cls(
            remote_id=remote_id,
            subject=mail.subject,
            sender=people(mail.sender),
            reply_to=[people(a) for a in mail.reply_to],
            to=[people(a) for a in mail.to],
            cc=[people(a) for a in mail.cc],
            date=mail.date,
            message_id=mail.message_id,
            in_reply_to=mail.in_reply_to,
            references=list(mail.references),
            text=mail.text,
            truncated=mail.truncated,
            from_html=mail.from_html,
            attachments=[MailAttachmentOut.of(a) for a in mail.attachments],
            attachments_complete=mail.attachments_complete,
            problems=list(mail.problems),
        )
