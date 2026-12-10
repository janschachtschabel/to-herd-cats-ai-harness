"""`smtplib` on a socket we dialled (plan M11 decisions 14, 15). The points it
overrides are pinned in `tests/test_mail_library.py`:

- `_get_socket` hands over the counting socket (`bounded.CountingSocket`), connected to
  a checked address and, for `tls`, already in TLS; `smtplib` resolves nothing (the
  EHLO name is given, so it never asks for the machine's own name either).
- `starttls` is ours: the extension must be offered and STARTTLS answered 220, else
  `mail.tls_required` before AUTH is sent; the reader made before TLS is dropped.
- Sign-in is `AUTH PLAIN` with the initial response, built here (`smtplib`'s own
  wants an ASCII password), only where the server offers PLAIN (else
  `mail.auth_unsupported`, the password not sent). A refusal by its code alone (review
  R9a-5): 504 `mail.auth_unsupported`, 454 `mail.unreachable` (for now), another 4xx
  `Throttled`, anything else (535) `NotAuthorized`.
"""

import base64
import smtplib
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
    Throttled,
)
from app.modules.mail.wire.bounded import CountingSocket
from app.modules.mail.wire.imap_session import plain

WAIT_SECONDS = 60  # a server's temporary refusal of AUTH (4xx): try again in a minute


class BoundedSMTP(smtplib.SMTP):
    def __init__(
        self, counting: CountingSocket, host: str, port: int, network: Network, *, helo: str
    ) -> None:
        self._counting = counting
        self._network = network
        self._name = host
        super().__init__(local_hostname=helo)
        code, _ = self.connect(host, port)
        if code != 220:
            raise MailFailed(PROTOCOL)

    def _get_socket(self, host: str, port: int, timeout: float) -> Any:
        return self._counting

    def starttls(self, *, context: Any = None) -> tuple[int, bytes]:
        self.ehlo_or_helo_if_needed()
        if not self.has_extn("starttls"):
            raise MailFailed(TLS_REQUIRED)
        code, reply = self.docmd("STARTTLS")
        if code != 220:
            raise MailFailed(TLS_REQUIRED)
        self._counting.secure(lambda raw: egress_tcp.tls(raw, self._name, self._network))
        self.file = None
        self.helo_resp = None
        self.ehlo_resp = None
        self.esmtp_features = {}
        self.does_esmtp = False
        return code, reply


def greet(client: BoundedSMTP, security: str) -> None:
    """EHLO, and STARTTLS with a second EHLO where the endpoint says so."""
    code, _ = client.ehlo()
    if code != 250:
        raise MailFailed(PROTOCOL)
    if security == "starttls":
        client.starttls()
        code, _ = client.ehlo()
        if code != 250:
            raise MailFailed(PROTOCOL)


def sign_in(client: BoundedSMTP, username: str, secret: SecretStr) -> None:
    if "PLAIN" not in client.esmtp_features.get("auth", "").upper().split():
        raise MailFailed(AUTH_UNSUPPORTED)
    response = base64.b64encode(plain(username, secret)).decode("ascii")
    code, _ = client.docmd("AUTH", "PLAIN " + response)
    if code == 235:
        return
    if code == 334:  # wants more than PLAIN's one answer: cancel
        client.docmd("*")
    if code == 504:
        raise MailFailed(AUTH_UNSUPPORTED)
    if code == 454:
        raise MailFailed(UNREACHABLE)
    if 400 <= code < 500:
        raise Throttled(WAIT_SECONDS)
    raise NotAuthorized()
