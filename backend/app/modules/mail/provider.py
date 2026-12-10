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
- This task brings `check`; listing, reading and news come in Task 9b, sending and the
  sent copy in Task 9c.
"""

from dataclasses import dataclass, field
from typing import Literal, Protocol

from pydantic import SecretStr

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

CODES = frozenset(
    {UNREACHABLE, BLOCKED, TLS, TLS_REQUIRED, AUTH_FAILED, TIMEOUT, PROTOCOL, BACKING_OFF}
    | {THROTTLED, AUTH_UNSUPPORTED}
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


class MailProvider(Protocol):
    async def check(self, access: Access) -> None:
        """Reach the servers, set up TLS, sign in and look at the inbox (IMAP: `EXAMINE
        INBOX`; SMTP: sign in and `QUIT`). Returns or raises `MailFailed`."""
        ...
