"""`imaplib` on a socket we dialled (plan M11 decisions 11, 13, 14). The points it
overrides are pinned in `tests/test_mail_library.py`:

- `_create_socket` hands over the counting socket (`bounded.CountingSocket`), already
  connected to a checked address and, for `tls`, already in TLS: `imaplib` resolves and
  dials nothing itself.
- `read(size)`, which `imaplib` calls for every literal a server announces, refuses a
  literal larger than the call asked for (`literal_limit`) or than the bytes left, with
  `mail.protocol`, before it reads a byte of it.
- `starttls` is ours: STARTTLS must be offered and accepted, else `mail.tls_required`
  before anything else is sent; a PREAUTH greeting before TLS is refused the same way.
- Sign-in is `AUTHENTICATE PLAIN` (Base64 of NUL, user, NUL, password), never a quoted
  `LOGIN`: no quoting rule of a server can turn the password into a second command.
  A refusal is judged by the tagged answer's type and response code, never its text
  (review R9a-5): `NO` (`[AUTHENTICATIONFAILED]` or none) the credentials
  (`NotAuthorized`), `NO [UNAVAILABLE]` for now (`mail.unreachable`), `BAD` or no
  `AUTH=PLAIN` among the capabilities the mechanism (`mail.auth_unsupported`, the
  password not sent). `_get_tagged_response` notes the tagged answer's type; `imaplib`
  files a tagged answer's response code under `untagged_responses`.
"""

import imaplib
from typing import Any

from pydantic import SecretStr

from app.core import egress_tcp
from app.core.egress import Network
from app.modules.mail.provider import (
    AUTH_UNSUPPORTED,
    PROTOCOL,
    TLS_REQUIRED,
    UNREACHABLE,
    MailFailed,
    NotAuthorized,
)
from app.modules.mail.wire.bounded import CountingSocket

CHECK_BYTES = 4096  # a check reads no literal larger than this
_FOR_NOW = ("UNAVAILABLE",)  # response codes of a refusal for now (RFC 5530)


class BoundedIMAP4(imaplib.IMAP4):
    def __init__(
        self, counting: CountingSocket, host: str, network: Network, *, literal_limit: int
    ) -> None:
        self._counting = counting
        self._network = network
        self.literal_limit = literal_limit
        self.answered: str | None = None  # the last tagged answer's type (OK, NO, BAD)
        super().__init__(host)

    def _create_socket(self, timeout: float | None) -> Any:
        return self._counting

    def read(self, size: int) -> bytes:
        if size > self.literal_limit or size > self._counting.left():
            raise MailFailed(PROTOCOL)
        return super().read(size)

    def _get_tagged_response(self, tag: str, expect_bye: bool = False) -> Any:
        found = super()._get_tagged_response(tag, expect_bye)  # type: ignore[misc]
        self.answered = found[0]
        return found

    def starttls(self, ssl_context: Any = None) -> Any:
        if self.state != "NONAUTH" or "STARTTLS" not in self.capabilities:
            raise MailFailed(TLS_REQUIRED)
        try:
            typ, data = self._simple_command("STARTTLS")
        except imaplib.IMAP4.error:
            raise MailFailed(TLS_REQUIRED) from None
        if typ != "OK":
            raise MailFailed(TLS_REQUIRED)
        self._counting.secure(lambda raw: egress_tcp.tls(raw, self.host, self._network))
        self.file = self._counting.makefile("rb")
        self._tls_established = True
        self._refresh_capabilities()
        return typ, data


def plain(username: str, secret: SecretStr) -> bytes:
    """The SASL PLAIN response (RFC 4616); a NUL in either part cannot be sent."""
    user, password = username.encode(), secret.get_secret_value().encode()
    if not user or not password or b"\0" in user or b"\0" in password:
        raise NotAuthorized()
    return b"\0" + user + b"\0" + password


def sign_in(client: BoundedIMAP4, username: str, secret: SecretStr) -> None:
    if "AUTH=PLAIN" not in client.capabilities:
        raise MailFailed(AUTH_UNSUPPORTED)
    response = plain(username, secret)
    for code in _FOR_NOW:
        client.untagged_responses.pop(code, None)
    client.answered = None
    try:
        client.authenticate("PLAIN", lambda _challenge: response)
    except imaplib.IMAP4.abort:
        raise
    except imaplib.IMAP4.error:
        failure = _refusal(client)
    else:
        return
    raise failure


def _refusal(client: BoundedIMAP4) -> MailFailed:
    """What a refused AUTHENTICATE means, by its type and response code alone."""
    if client.answered == "BAD":
        return MailFailed(AUTH_UNSUPPORTED)
    if any(code in client.untagged_responses for code in _FOR_NOW):
        return MailFailed(UNREACHABLE)
    return NotAuthorized()


def secure_start(client: BoundedIMAP4, security: str) -> None:
    """After the greeting: STARTTLS where the endpoint says so (a PREAUTH greeting in
    plain text is refused: it would skip TLS)."""
    if security != "starttls":
        return
    if client.state != "NONAUTH":
        raise MailFailed(TLS_REQUIRED)
    client.starttls()


def examine_inbox(client: BoundedIMAP4) -> None:
    """`EXAMINE INBOX`: read-only, nothing in the mailbox changes."""
    typ, _ = client.select("INBOX", readonly=True)
    if typ != "OK":
        raise MailFailed(PROTOCOL)
