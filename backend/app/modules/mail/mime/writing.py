"""Writing a mail (plan M11 decision 15): `compose` builds the bytes of one plain-text
message from a draft, as pure function; the helpers make a `Message-ID`, a reply's
subject and its recipients.

- The sender is always the mailbox's address (the caller's `sender`); To and Cc
  together at least one, no Bcc, no attachments, no signature.
- A line break or control character in a subject, a name, an address or a message id,
  and a lone surrogate there or in the text (nothing UTF-8 can write), is
  `InvalidOutgoing(mail.header_invalid)`; a local part that is not ASCII, and an
  address holding `=?` (it would be read as an encoded word, re-check RC2-8-3), is
  `mail.address_unsupported` (SMTPUTF8 is not spoken); a domain in Unicode goes out
  as punycode (IDNA).
- An id is at most `headers.MAX_ID` characters: a longer `In-Reply-To` or reference
  is left out, a longer `Message-ID` refused. `References` keeps the last
  `MAX_REFERENCES`; the text is UTF-8, quoted-printable. No line passes SMTP's 998
  octets (the policy folds every header field).
- A subject or name holding what reads as an encoded word is written as encoded
  words of its own (`header_words`, review RC8-7): what goes out decodes to what was
  typed, never to the text such a word stands for.
"""

import re
import secrets
from datetime import datetime
from email import policy
from email.headerregistry import Address as HeaderAddress
from email.message import EmailMessage
from email.utils import format_datetime
from typing import NamedTuple

import idna

from app.modules.mail.mime import header_words, problems
from app.modules.mail.mime.headers import MAX_ID, Address
from app.modules.mail.mime.reading import ReadMail

MAX_REFERENCES = 20
MAX_HEADER_TEXT = 998
# A field stored as written (`header_words`) is never folded again: refolding would
# read its words back into text.
_POLICY = policy.SMTP.clone(refold_source="none")
_LOCAL = re.compile(r"[A-Za-z0-9!#$%&'*+/=?^_`{|}~-]+(\.[A-Za-z0-9!#$%&'*+/=?^_`{|}~-]+)*")
_LABEL = re.compile(r"[A-Za-z0-9]([A-Za-z0-9-]{0,61}[A-Za-z0-9])?")
_MESSAGE_ID = re.compile(r"<[!-;=?-~]+>")  # printable ASCII without < > or space
_REPLY_PREFIX = re.compile(r"^(\s*(re|aw)\s*:\s*)+", re.IGNORECASE)


class Outgoing(NamedTuple):
    to: tuple[Address, ...]
    cc: tuple[Address, ...]
    subject: str
    text: str
    in_reply_to: str | None
    references: tuple[str, ...]


class InvalidOutgoing(ValueError):
    """A draft that cannot be written as it is (`code` in `problems.CODES`)."""

    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code


def _encodable(value: str) -> str:
    """`value` if it can be written as UTF-8 (a lone surrogate cannot: re-check
    RC2-8-4), else `mail.header_invalid`."""
    try:
        value.encode("utf-8")
    except UnicodeEncodeError:
        raise InvalidOutgoing(problems.HEADER_INVALID) from None
    return value


def _header_text(value: str) -> str:
    if len(value) > MAX_HEADER_TEXT or any(
        ord(c) < 0x20 or 0x7F <= ord(c) < 0xA0 or c in "  " for c in value
    ):
        raise InvalidOutgoing(problems.HEADER_INVALID)
    return _encodable(value)


def domain_ascii(domain: str) -> str:
    """`domain` in ASCII, each label checked. A domain that is not ASCII is written as
    today's IDNA names it (UTS-46, non-transitional: `ß` stays `ß`, never Python's IDNA
    2003 codec, which makes it `ss`, another domain); one IDNA refuses is unsupported,
    so is an ASCII `xn--` label IDNA cannot decode."""
    ascii_domain = domain
    if not domain.isascii():
        try:
            ascii_domain = idna.encode(domain, uts46=True, transitional=False).decode("ascii")
        except (UnicodeError, ValueError):  # idna.IDNAError is a UnicodeError
            raise InvalidOutgoing(problems.ADDRESS_UNSUPPORTED) from None
    labels = ascii_domain.split(".")
    if len(ascii_domain) > 253 or not all(_LABEL.fullmatch(label) for label in labels):
        raise InvalidOutgoing(problems.HEADER_INVALID)
    for label in labels:
        if label[:4].lower() == "xn--":  # an A-label must be one IDNA decodes
            try:
                idna.decode(label.lower())
            except (UnicodeError, ValueError):
                raise InvalidOutgoing(problems.ADDRESS_UNSUPPORTED) from None
    return ascii_domain.lower()


def _address(person: Address) -> HeaderAddress:
    name = _header_text(person.name)
    local, at, domain = _header_text(person.address).rpartition("@")
    if not at or not local or not domain:
        raise InvalidOutgoing(problems.HEADER_INVALID)
    if "=?" in person.address:  # would be read as an encoded word (re-check RC2-8-3)
        raise InvalidOutgoing(problems.ADDRESS_UNSUPPORTED)
    if not local.isascii():
        raise InvalidOutgoing(problems.ADDRESS_UNSUPPORTED)
    if not _LOCAL.fullmatch(local) or len(local) > 64:
        raise InvalidOutgoing(problems.HEADER_INVALID)
    return HeaderAddress(display_name=name, username=local, domain=domain_ascii(domain))


def _message_id(value: str) -> str:
    if not _MESSAGE_ID.fullmatch(value) or len(value) > MAX_ID:
        raise InvalidOutgoing(problems.HEADER_INVALID)
    return value


def _replied(values: tuple[str, ...]) -> list[str]:
    """The ids a reply names, each checked; one beyond `MAX_ID` is left out (`read`
    keeps none such, and a line of it could pass SMTP's 998 octets)."""
    return [_message_id(value) for value in values if len(value) <= MAX_ID]


def _people(message: EmailMessage, field: str, people: tuple[Address, ...]) -> None:
    """An address field; one whose names hold what reads as an encoded word written
    by `header_words` (RC8-7), never given to `email`'s parser."""
    found = [_address(person) for person in people]
    if not any(header_words.needs_words(person.display_name) for person in found):
        message[field] = found
        return
    pairs = [(person.display_name, person.addr_spec) for person in found]
    message.set_raw(field, header_words.address_list(pairs))


def _subject(message: EmailMessage, subject: str) -> None:
    if header_words.needs_words(subject):
        message.set_raw("Subject", header_words.folded(header_words.encoded_words(subject)))
    else:
        message["Subject"] = subject


def compose(
    draft: Outgoing, *, sender: Address, message_id: str, now: datetime, unasked: bool = False
) -> bytes:
    """The bytes of `draft` as one `text/plain` mail from `sender`; `unasked`: no person
    released it, so it says that a machine sent it (RFC 3834), and none answers it."""
    if not draft.to and not draft.cc:
        raise InvalidOutgoing(problems.HEADER_INVALID)
    message = EmailMessage(policy=_POLICY)
    _people(message, "From", (sender,))
    if draft.to:
        _people(message, "To", draft.to)
    if draft.cc:
        _people(message, "Cc", draft.cc)
    _subject(message, _header_text(draft.subject))
    message["Date"] = format_datetime(now)
    message["Message-ID"] = _message_id(message_id)
    replied = _replied((draft.in_reply_to,) if draft.in_reply_to else ())
    if replied:
        message["In-Reply-To"] = replied[0]
    references = _replied(draft.references)[-MAX_REFERENCES:]
    if references:
        message["References"] = " ".join(references)
    if unasked:
        message["Auto-Submitted"] = "auto-replied" if replied else "auto-generated"
    body = _encodable(draft.text).replace("\r\n", "\n").replace("\r", "\n")
    message.set_content(body, subtype="plain", charset="utf-8", cte="quoted-printable")
    return message.as_bytes()


def check(draft: Outgoing) -> None:
    """Every field of `draft` as `compose` would write it (`InvalidOutgoing` else), the
    recipients allowed to be none yet: a draft is checked when it is saved (task 13)."""
    for person in (*draft.to, *draft.cc):
        _address(person)
    _header_text(draft.subject)
    _encodable(draft.text)
    _replied((draft.in_reply_to,) if draft.in_reply_to else ())
    _replied(draft.references)


def envelope(people: tuple[Address, ...]) -> list[str]:
    """The plain ASCII addresses SMTP's envelope and Gmail's check take: a Unicode
    domain as IDNA writes it (as `compose` writes the field)."""
    return [_address(person).addr_spec for person in people]


def valid_id(value: str) -> bool:
    """Whether `value` is an id a reply may name (`<…>`, at most `MAX_ID`)."""
    return len(value) <= MAX_ID and _MESSAGE_ID.fullmatch(value) is not None


def new_message_id(domain: str) -> str:
    """A fresh `<…@domain>` (128 random bits); beyond `MAX_ID` characters (a domain of
    more than 216) `mail.header_invalid`."""
    return _message_id(f"<{secrets.token_hex(16)}@{domain_ascii(domain)}>")


def reply_subject(subject: str) -> str:
    """`Re: ` exactly once in front (any `Re:`/`AW:` before it goes)."""
    return "Re: " + _REPLY_PREFIX.sub("", subject).lstrip()


def reply_recipients(mail: ReadMail, own: str, *, all: bool) -> tuple[list[Address], list[Address]]:
    """(To, Cc) of a reply: `Reply-To` before `From`; replying to all adds the other
    recipients, never the mailbox's own address and nobody twice."""
    own_folded = own.casefold()
    seen = {own_folded}
    to: list[Address] = []
    cc: list[Address] = []

    def add(target: list[Address], people: tuple[Address, ...]) -> None:
        for person in people:
            folded = person.address.casefold()
            if person.address and folded not in seen:
                seen.add(folded)
                target.append(person)

    add(to, mail.reply_to or ((mail.sender,) if mail.sender.address else ()))
    if all:
        add(to, mail.to)
        add(cc, mail.cc)
    return to, cc
