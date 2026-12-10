"""What a mail provider is (plan M11 decision 11): one interface, `MailProvider`, that
IMAP/SMTP (`wire/imap_provider.ImapProvider`) and the Gmail API (Task 10) fulfil.

- Every method is `async` and is called with no transaction open and no pooled
  connection held (I5); what it is given are plain values (`Access`, `Endpoint`),
  never rows.
- The state of a mailbox is never changed: IMAP only `EXAMINE` and `BODY.PEEK`; the one
  effect outside is sending (Task 9c).
- Failures are `MailFailed` with a fixed code from `CODES` (I9): never anything a
  server said, never a host, never a secret. `NotAuthorized` and `Throttled` are its
  own kinds, so a caller can say "connect again" or "wait"; only a refusal of the
  credentials is `NotAuthorized` (`mail.auth_failed`).
- Task 9a brought `check`; Task 9b listing, search, reading and news (`Listing`,
  `Fetched`, `News`; a `Cursor` is the provider's own fixed form, for IMAP
  `<uidvalidity>-<uid>` like a remote id); sending and the sent copy come in Task 9c.
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import IO, Literal, NamedTuple, Protocol

from pydantic import SecretStr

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

CODES = frozenset(
    {UNREACHABLE, BLOCKED, TLS, TLS_REQUIRED, AUTH_FAILED, TIMEOUT, PROTOCOL, BACKING_OFF}
    | {THROTTLED, AUTH_UNSUPPORTED}
    | {NOT_FOUND, TOO_LARGE, SEARCH_TOO_BROAD, CURSOR_STALE}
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
    (`repr=False`; plaintext only in the sign-in command of the connection, I10).
    Task 10 adds the Google access for `gmail`."""

    kind: Literal["imap", "gmail"]
    username: str
    secret: SecretStr | None = field(default=None, repr=False)
    imap: Endpoint | None = None
    smtp: Endpoint | None = None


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
