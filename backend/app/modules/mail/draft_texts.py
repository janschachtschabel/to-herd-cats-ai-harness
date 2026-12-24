"""A draft's fields as text (plan M11 task 13, decision 15), pure: the people of a draft
as stored (`{name, address}`) and as `headers.Address`, a draft as the `Outgoing`
`writing.compose` writes, its checks as API errors, and a reply prefilled from the
mail it answers (`reply_of`).

- Checks: To and Cc together at most `MAX_RECIPIENTS` (422
  `mail.recipients_too_many`), nobody twice (422 `mail.recipient_twice`), each field
  as `compose` writes it (422 `mail.header_invalid`, `mail.address_unsupported`); the
  text without NUL (422 `mail.text_invalid`).
- A reply goes to `Reply-To` before `From` (`writing.reply_recipients`; more than
  `MAX_RECIPIENTS` people, a reply-all to a large list, is 422
  `mail.recipients_too_many`, never cut to the first 50), its subject
  `Re: ` once, `In-Reply-To` the mail's id and `References` its references and id (the
  last 20; ids `compose` would refuse left out), its text two empty lines and the mail
  quoted line by line under a fixed line naming its sender (with the address) and its
  date in UTC, cut to `TEXT_MAX`; names and the subject as one line each. A reply is
  saved as prefilled, unchecked: an address `compose` refuses is refused when the
  draft is saved again or sent, so she sees it and takes it out. The quote is data of
  the mail, never translated, like `quoting.NO_SUBJECT` (task 14)."""

from collections.abc import Sequence
from datetime import UTC
from typing import Any, NamedTuple

from app.core.errors import ValidationFailed
from app.modules.mail.draft_models import SUBJECT_MAX, TEXT_MAX
from app.modules.mail.mime.headers import Address
from app.modules.mail.mime.reading import ReadMail
from app.modules.mail.mime.writing import (
    MAX_REFERENCES,
    InvalidOutgoing,
    Outgoing,
    check,
    reply_recipients,
    reply_subject,
    valid_id,
)
from app.modules.mail.outgoing import MAX_RECIPIENTS

TOO_MANY = "mail.recipients_too_many"
TWICE = "mail.recipient_twice"
TEXT_INVALID = "mail.text_invalid"


class Prefilled(NamedTuple):
    """What a reply starts with."""

    to: list[Address]
    cc: list[Address]
    subject: str
    text: str
    in_reply_to: str | None
    references: list[str]


def stored(people: Sequence[Address]) -> list[dict[str, Any]]:
    return [{"name": person.name, "address": person.address} for person in people]


def people_of(values: Sequence[dict[str, Any]]) -> tuple[Address, ...]:
    return tuple(Address(str(v.get("name", "")), str(v.get("address", ""))) for v in values)


def outgoing(
    to: Sequence[Address],
    cc: Sequence[Address],
    subject: str,
    text: str,
    in_reply_to: str | None,
    references: Sequence[str],
) -> Outgoing:
    return Outgoing(tuple(to), tuple(cc), subject, text, in_reply_to, tuple(references))


def checked(draft: Outgoing) -> Outgoing:
    """`draft` when it may be saved, else 422 with the field's code."""
    people = (*draft.to, *draft.cc)
    if len(people) > MAX_RECIPIENTS:
        raise ValidationFailed(code=TOO_MANY)
    if len({person.address.casefold() for person in people}) != len(people):
        raise ValidationFailed(code=TWICE)
    if "\0" in draft.text:
        raise ValidationFailed(code=TEXT_INVALID)
    try:
        check(draft)
    except InvalidOutgoing as refused:
        raise ValidationFailed(code=refused.code) from None
    return draft


def reply_of(mail: ReadMail, own: str, *, all: bool, locale: str = "de") -> Prefilled:
    to, cc = reply_recipients(mail, own, all=all)
    to = [Address(_line(p.name), p.address) for p in to]
    cc = [Address(_line(p.name), p.address) for p in cc]
    if len(to) + len(cc) > MAX_RECIPIENTS:
        raise ValidationFailed(code=TOO_MANY)  # never cut silently (review M11 task 13)
    replied = mail.message_id if mail.message_id and valid_id(mail.message_id) else None
    chain = [ref for ref in mail.references if valid_id(ref)]
    if replied is not None:
        chain.append(replied)
    return Prefilled(
        to=to,
        cc=cc,
        subject=reply_subject(_line(mail.subject))[:SUBJECT_MAX],
        text=_quoted(mail, locale),
        in_reply_to=replied,
        references=chain[-MAX_REFERENCES:],
    )


def _line(value: str) -> str:
    """`value` as one header line: what `compose` refuses there (controls, line and
    paragraph separators) left out."""
    return "".join(c for c in value if c.isprintable() or c == " ")


def _quoted(mail: ReadMail, locale: str) -> str:
    """The mail quoted under a line in the replying person's language (`locale`)."""
    date = None if mail.date is None else mail.date.astimezone(UTC)
    sender = mail.sender.shown()
    if locale == "en":
        when = f"On {date:%Y-%m-%d %H:%M} UTC, " if date is not None else ""
        head = f"\n\n{when}{sender} wrote:\n"
    else:
        when = f"Am {date:%d.%m.%Y %H:%M} UTC " if date is not None else ""
        head = f"\n\n{when}schrieb {sender}:\n"
    lines = mail.text.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    body = "\n".join(f"> {line}" if line else ">" for line in lines)
    return (head + body).replace("\0", "")[:TEXT_MAX]
