"""A mailbox's servers as a person types them (plan M11 task 11, decision 14).

- `normalise(host, port, security, role)`: the host in its one spelling
  (`connectors/origins.host_spelling`: lower case, IDNA, no trailing dot, at most 253
  characters, an IPv6 address in brackets; anything else 422 `mailbox.host_invalid`)
  and a port of the role's (`PORTS`: IMAP 993 and 143, SMTP 465 and 587) unless the
  operator lists the host in `HERD_MAIL_ALLOWED_HOSTS` (by name or by a network holding
  the address it is written as); else 422 `mailbox.port_refused`. A private address is
  judged when the server is reached (`core/egress_tcp.py`, `mail.blocked`): every
  connection is checked before anything is stored.
- `origin(endpoint, role)`: the origin the mailbox's password is kept for
  (`imaps://host:port` with TLS from the first byte, `imap://…` with STARTTLS; SMTP's
  `smtps`/`smtp`), as `connectors/origins.mail_origin_of` spells it.
- `files_sent_itself(host)`: Google's servers file a sent mail into the sent folder
  themselves, so `mailbox.file_sent` starts off for them."""

from typing import Literal

from app.core import egress
from app.core.errors import ValidationFailed
from app.modules.connectors.origins import InvalidOrigin, host_spelling
from app.modules.mail.provider import Endpoint, Security
from app.modules.mail.wire import connection

type Role = Literal["imap", "smtp"]

PORTS: dict[str, frozenset[int]] = {
    "imap": frozenset({993, 143}),
    "smtp": frozenset({465, 587}),
}
_SCHEMES: dict[tuple[str, str], str] = {
    ("imap", "tls"): "imaps",
    ("imap", "starttls"): "imap",
    ("smtp", "tls"): "smtps",
    ("smtp", "starttls"): "smtp",
}
_GOOGLE = ("gmail.com", "googlemail.com")


def normalise(host: str, port: int, security: Security, role: Role) -> Endpoint:
    try:
        spelled = host_spelling(host.strip())
    except InvalidOrigin:
        raise ValidationFailed(code="mailbox.host_invalid") from None
    if not 0 < port < 65536:
        raise ValidationFailed(code="mailbox.port_refused")
    if port not in PORTS[role]:
        bare = spelled.strip("[]")
        if not connection.rules().listed(bare, egress.literal_address(bare)):
            raise ValidationFailed(code="mailbox.port_refused")
    return Endpoint(spelled, port, security)


def origin(endpoint: Endpoint, role: Role = "imap") -> str:
    return f"{_SCHEMES[(role, endpoint.security)]}://{endpoint.host}:{endpoint.port}"


def files_sent_itself(host: str) -> bool:
    return any(host == name or host.endswith(f".{name}") for name in _GOOGLE)
