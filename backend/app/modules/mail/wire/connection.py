"""One connection to a mail server (plan M11 decisions 13, 14), in two halves:

- `reach` on the event loop: the endpoint's host resolved and checked
  (`core/egress_tcp.resolve_checked`: mail ports only, no private address unless
  `HERD_MAIL_ALLOWED_HOSTS` lists the host) into a `Reached`, plain values the thread
  takes (the password in `repr=False`).
  Names are resolved in the wire's own threads (`pool.lookup`), within the seconds
  given, which the provider takes from its call's one deadline (review R9a-4).
- `imap`/`smtp` in a pool thread (`wire/pool.run`): dial exactly the checked address
  (each socket held by the call's `Line` before it connects, all within the call's
  end, review R9a-1),
  TLS as the endpoint says (`tls` at once, `starttls` after the greeting, never derived
  from the port), the counting socket around it (`max_bytes` plus `bounded.OVERHEAD`,
  each command's socket timeout `COMMAND_SECONDS`), signed in; every failure leaves as a
  `MailFailed` with a fixed code and the server's part (`wire/codes.py`).
"""

import socket
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from dataclasses import dataclass, field
from urllib.parse import urlsplit

from pydantic import SecretStr

from app.core import egress_tcp
from app.core.config import get_settings
from app.core.egress import EgressBlocked, Network
from app.core.egress_allowance import parse_allowance
from app.core.egress_tcp import Checked, TcpRules, TcpTimeout, TcpUnreachable
from app.modules.mail.provider import Access, MailFailed, Part
from app.modules.mail.wire import imap_session, pool, smtp_session
from app.modules.mail.wire.bounded import OVERHEAD, CountingSocket
from app.modules.mail.wire.codes import translated
from app.modules.mail.wire.imap_session import BoundedIMAP4
from app.modules.mail.wire.pool import Line
from app.modules.mail.wire.smtp_session import BoundedSMTP

COMMAND_SECONDS = 15.0  # a socket's timeout for each command: the thread always ends
CALL_SECONDS = 30.0  # one provider call in all; then the event loop cuts the socket


def rules() -> TcpRules:
    allowance = parse_allowance(get_settings().mail_allowed_hosts, "HERD_MAIL_ALLOWED_HOSTS")
    return TcpRules(egress_tcp.MAIL_PORTS, allowance)


def helo_name() -> str:
    """The name we give in EHLO: the installation's public host, else `localhost`."""
    public = get_settings().public_url
    host = urlsplit(public).hostname if public else None
    return host or "localhost"


@dataclass(frozen=True, slots=True)
class Reached:
    checked: Checked
    security: str
    username: str
    secret: SecretStr = field(repr=False)
    network: Network
    part: Part


async def reach(
    access: Access, part: Part, *, network: Network | None = None, seconds: float = COMMAND_SECONDS
) -> Reached:
    endpoint = access.imap if part == "imap" else access.smtp
    if endpoint is None or access.secret is None:
        raise ValueError(f"an {part} access needs its endpoint and password")
    used = network or egress_tcp.network(resolver=pool.lookup)
    failure: MailFailed
    try:
        checked = await egress_tcp.resolve_checked(
            endpoint.host, endpoint.port, rules(), used, seconds
        )
    except (EgressBlocked, TcpTimeout, TcpUnreachable) as exc:
        failure = translated(exc, None, part)
    else:
        return Reached(checked, endpoint.security, access.username, access.secret, used, part)
    raise failure


class _Dialling:
    """A socket being dialled, held by the call's `Line`: the cut shuts it down, which
    ends a connect still under way."""

    def __init__(self, sock: socket.socket) -> None:
        self.sock = sock

    def cut(self) -> None:
        if isinstance(self.sock, socket.socket):
            try:
                socket.socket.shutdown(self.sock, socket.SHUT_RDWR)
            except OSError:
                pass

    def close(self) -> None:
        self.sock.close()


@contextmanager
def _opened(
    reached: Reached, line: Line, max_bytes: int, command_seconds: float
) -> Iterator[CountingSocket]:
    counting: CountingSocket | None = None
    failure: MailFailed | None = None
    try:
        dialled = egress_tcp.dial(
            reached.checked,
            command_seconds,
            until=line.until,
            hold=lambda sock: line.hold(_Dialling(sock)),
        )
        counting = CountingSocket(dialled, max_bytes + OVERHEAD)
        line.hold(counting)
        if reached.security == "tls":
            host, network = reached.checked.host, reached.network
            counting.secure(lambda raw: egress_tcp.tls(raw, host, network))
        yield counting
    except Exception as exc:
        failure = translated(exc, counting, reached.part)
    finally:
        if counting is not None:
            counting.close()
    if failure is not None:
        raise failure


def _quietly(step: Callable[[], object]) -> None:
    try:
        step()
    except Exception:  # the work is done; a failing goodbye changes nothing
        return


@contextmanager
def imap(
    reached: Reached, line: Line, *, max_bytes: int, command_seconds: float = COMMAND_SECONDS
) -> Iterator[BoundedIMAP4]:
    """A signed-in IMAP client (in the pool's thread); literals up to `max_bytes`."""
    with _opened(reached, line, max_bytes, command_seconds) as counting:
        client = BoundedIMAP4(
            counting, reached.checked.host, reached.network, literal_limit=max_bytes
        )
        imap_session.secure_start(client, reached.security)
        if client.state == "NONAUTH":
            imap_session.sign_in(client, reached.username, reached.secret)
        yield client
        _quietly(client.logout)


@contextmanager
def smtp(
    reached: Reached, line: Line, *, max_bytes: int, command_seconds: float = COMMAND_SECONDS
) -> Iterator[BoundedSMTP]:
    """A signed-in SMTP client (in the pool's thread)."""
    with _opened(reached, line, max_bytes, command_seconds) as counting:
        checked = reached.checked
        client = BoundedSMTP(
            counting, checked.host, checked.port, reached.network, helo=helo_name()
        )
        smtp_session.greet(client, reached.security)
        smtp_session.sign_in(client, reached.username, reached.secret)
        yield client
        _quietly(client.quit)
