"""What a mail provider is (plan M11 decision 11): one interface, `MailProvider`, that
IMAP/SMTP (`wire/imap_provider.ImapProvider`) and the Gmail API
(`gmail/provider.GmailProvider`, Task 10) fulfil.

- Every method is `async` and is called with no transaction open and no pooled
  connection held (I5); what it is given are plain values (`Access`, `Endpoint`),
  never rows.
- The state of a mailbox is never changed: IMAP only `EXAMINE` and `BODY.PEEK`; the
  effects outside are sending and the copy of a sent mail in the folder marked `\\Sent`
  (Task 9c, decision 15).
- Failures are `MailFailed` with a fixed code from `CODES` (I9): never anything a
  server said, never a host, never a secret. `NotAuthorized` and `Throttled` are its
  own kinds, so a caller can say "connect again" or "wait"; only a refusal of the
  credentials is `NotAuthorized` (`mail.auth_failed`).
- Task 9a brought `check`; Task 9b listing, search, reading and news (`Listing`,
  `Fetched`, `News`; a `Cursor` is the provider's own fixed form, for IMAP
  `<uidvalidity>-<uid>` like a remote id); Task 9c sending (`send`: everyone or nobody,
  `SendRefused` when surely nothing went out, `SendUnknown` when it may have) and the
  sent copy (`file_sent`).
"""

from collections.abc import Sequence
from dataclasses import dataclass, field
from datetime import datetime
from typing import IO, Literal, NamedTuple, Protocol

from pydantic import SecretStr

from app.core.google_api import GoogleAccess
from app.modules.mail.mime.headers import Head

UNREACHABLE = "mail.unreachable"
BLOCKED = "mail.blocked"
TLS = "mail.tls"
TLS_REQUIRED = "mail.tls_required"
AUTH_FAILED = "mail.auth_failed"
TIMEOUT = "mail.timeout"
PROTOCOL = "mail.protocol"
BACKING_OFF = "mail.backing_off"
THROTTLED = "mail.throttled"
# The server signs in no other way than we do (no AUTH PLAIN; IMAP BAD, SMTP 504):
# not the password's fault (review R9a-5).
AUTH_UNSUPPORTED = "mail.auth_unsupported"
# Task 9b: a mail no longer there (or its UIDVALIDITY changed), a mail beyond the
# caller's cap, a search whose answer is beyond its bytes, a list cursor of another
# UIDVALIDITY (the list starts again).
NOT_FOUND = "mail.not_found"
TOO_LARGE = "mail.too_large"
SEARCH_TOO_BROAD = "mail.search_too_broad"
CURSOR_STALE = "mail.cursor_stale"
# Task 9c: a recipient the server refused (nobody got the mail), the server refusing the
# sender, the text or the mail, and the copy of a sent mail refused by the IMAP server.
RECIPIENT_REFUSED = "mail.recipient_refused"
SEND_REFUSED = "mail.send_refused"
SENT_COPY_FAILED = "mail.sent_copy_failed"
# A send the wire's threads could not take (`mime_bounded.MailBusy` before anything was
# dialled): `SendRefused`, surely nothing went out (review R9c-3).
BUSY = "mail.busy"
# Task 10: Google refuses the whole account or project (the Gmail API not enabled, a
# domain's policy): not the person's credentials, so never "connect again".
ACCOUNT_REFUSED = "mail.account_refused"

CODES = frozenset(
    {UNREACHABLE, BLOCKED, TLS, TLS_REQUIRED, AUTH_FAILED, TIMEOUT, PROTOCOL, BACKING_OFF}
    | {THROTTLED, AUTH_UNSUPPORTED}
    | {NOT_FOUND, TOO_LARGE, SEARCH_TOO_BROAD, CURSOR_STALE}
    | {RECIPIENT_REFUSED, SEND_REFUSED, SENT_COPY_FAILED, BUSY}
    | {ACCOUNT_REFUSED}
)

Security = Literal["tls", "starttls"]
SECURITIES: frozenset[str] = frozenset({"tls", "starttls"})
Part = Literal["imap", "smtp"]


class MailFailed(Exception):
    """A provider call failed; `code` is one of `CODES` (any other word becomes
    `mail.protocol`), `part` says which server of an IMAP mailbox failed, if known."""

    def __init__(self, code: str, *, part: Part | None = None) -> None:
        self.code = code if code in CODES else PROTOCOL
        self.part = part
        super().__init__(self.code)

    def fresh(self) -> "MailFailed":
        """The same failure as a new object: no traceback, cause or context (a library
        error with server text) comes along (I9)."""
        copy = type(self).__new__(type(self))
        Exception.__init__(copy, self.code)
        copy.__dict__.update(self.__dict__)
        return copy


class NotAuthorized(MailFailed):
    """The server refused the credentials: the person must give them again."""

    def __init__(self, code: str = AUTH_FAILED, *, part: Part | None = None) -> None:
        super().__init__(code, part=part)


class Missing(MailFailed):
    """The mail is not there (any more): a 404 like an unknown id."""

    def __init__(self, *, part: Part | None = None) -> None:
        super().__init__(NOT_FOUND, part=part)


class SendRefused(MailFailed):
    """Sending failed and surely nothing went out: a refusal before the server
    confirmed the end of the text (`code` says what: `mail.recipient_refused`,
    `mail.send_refused`, or the connection's own code, `mail.auth_failed` among them,
    `mail.busy` when the wire's threads were all taken)."""


class SendUnknown(MailFailed):
    """Sending broke off after the text began: the mail may have gone out (`code` the
    cause, `mail.timeout`, `mail.unreachable`, `mail.protocol`). Never sent again on
    its own."""


class Throttled(MailFailed):
    """The provider asks to wait `retry_after` seconds."""

    def __init__(self, retry_after: int, *, part: Part | None = None) -> None:
        super().__init__(THROTTLED, part=part)
        self.retry_after = retry_after


@dataclass(frozen=True, slots=True)
class Endpoint:
    """One server: a host, a port and how TLS is reached. `security` is always given
    (decision 14): it is never derived from the port, so 993 with `starttls` is what it
    says."""

    host: str
    port: int
    security: Security

    def __post_init__(self) -> None:
        if self.security not in SECURITIES:
            raise ValueError("security must be tls or starttls")


@dataclass(frozen=True, slots=True)
class Access:
    """What a provider call needs, as plain values. The password is in `secret` alone
    (`repr=False`; plaintext only in the sign-in command of the connection, I10);
    Gmail's access is `google` (`repr=False`: its functions reach the token)."""

    kind: Literal["imap", "gmail"]
    username: str
    secret: SecretStr | None = field(default=None, repr=False)
    imap: Endpoint | None = None
    smtp: Endpoint | None = None
    address: str | None = None  # the mailbox's address: the sender (decision 15)
    google: GoogleAccess | None = field(default=None, repr=False)


MAX_PAGE = 50  # mails of one list page (decision 13)


def page_limit(limit: int) -> int:
    """`limit` when a page may hold that many (1 to `MAX_PAGE`), else `ValueError`."""
    if not isinstance(limit, int) or isinstance(limit, bool) or not 0 < limit <= MAX_PAGE:
        raise ValueError("a page holds 1 to 50 mails")
    return limit


type Cursor = str  # the provider's own fixed form (IMAP: `<uidvalidity>-<uid>`)


class Listed(NamedTuple):
    """One mail of a list: its head from the five fields (`headers.read_head`), its
    size, whether it was seen, and when it arrived (IMAP `INTERNALDATE`, in UTC; None
    when the server's date lies outside 1970–2399)."""

    remote_id: str
    head: Head
    size: int
    seen: bool
    date: datetime | None


class Listing(NamedTuple):
    items: list[Listed]  # newest first
    next: Cursor | None  # what to pass as `before` for the next page


class Fetched(NamedTuple):
    raw: bytes  # at most the `max_bytes` asked for
    complete: bool  # the whole mail
    size: int  # the whole mail's size, as the server says
    thread: str | None = None  # Gmail's thread of the mail (a reply goes into it)


class News(NamedTuple):
    items: list[Listed]  # oldest first
    cursor: Cursor  # what to pass as `since` next time
    reset: bool  # the cursor no longer held (UIDVALIDITY changed): read since the floor


class MailProvider(Protocol):
    async def check(self, access: Access) -> None:
        """Reach the servers, set up TLS, sign in and look at the inbox (IMAP: `EXAMINE
        INBOX`; SMTP: sign in and `QUIT`). Returns or raises `MailFailed`."""
        ...

    async def list_inbox(self, access: Access, before: Cursor | None, limit: int) -> Listing:
        """The inbox newest first, at most `limit` (≤ 50) mails before `before`."""
        ...

    async def search(self, access: Access, text: str, before: Cursor | None, limit: int) -> Listing:
        """Mails of the last 365 days holding `text`, newest first."""
        ...

    async def fetch_text(self, access: Access, remote_id: str, max_bytes: int) -> Fetched:
        """At most the first `max_bytes` of a mail."""
        ...

    async def fetch_to(
        self, access: Access, remote_id: str, file: IO[bytes], max_bytes: int
    ) -> int:
        """The whole mail into `file` (never held in memory); beyond `max_bytes`
        `mail.too_large`. Returns the bytes written."""
        ...

    async def news(self, access: Access, since: Cursor | None, floor: datetime) -> News:
        """What arrived after `since`; without one, or when it no longer holds, what
        arrived at or after `floor`."""
        ...

    async def send(
        self, access: Access, raw: bytes, recipients: Sequence[str], *, thread: str | None
    ) -> None:
        """`raw` from the mailbox's address to exactly `recipients`, all or none:
        returns once the server took it, else `SendRefused` (surely nothing went out)
        or `SendUnknown` (it may have). Never tried again on its own. `thread` is
        Gmail's thread of a reply (IMAP: unused)."""
        ...

    async def file_sent(self, access: Access, raw: bytes) -> bool:
        """A copy of a sent mail in the folder the server marks `\\Sent`; False when it
        names none (no copy), `MailFailed` when it refuses the copy."""
        ...
