"""The guard on outbound TCP for mail (plan M11 decision 14): IMAP and SMTP hosts a
person types in reach no private address and no port but a mail port.

- Two steps. `resolve_checked` runs on the event loop: the name is resolved and every
  answer judged by `egress.checked_addresses` (one forbidden answer blocks the name;
  link-local and metadata addresses are never allowed, `egress_addresses._NEVER`); the first
  `MAX_ADDRESSES` (4) are kept. `dial` runs in a thread and connects to exactly the
  addresses checked, never resolving again, so a DNS answer that changes between the
  two (rebinding) cannot slip through. All its connects share one end (`until`), and
  each socket is handed to the caller (`hold`) before it connects, so a cut from the
  event loop ends a connect at once (`shutdown` wakes a socket still connecting) and
  the next address is never tried (review R9a-1).
- Ports: only `MAIL_PORTS` (993 and 143 for IMAP, 465 and 587 for SMTP). A host the
  operator lists (`HERD_MAIL_ALLOWED_HOSTS`, `egress_allowance.py`: by name, or an
  address in a listed network) may use another port and resolve to a private address.
- No proxy: the operator's egress proxy (`HERD_AI_EGRESS_PROXY`) speaks HTTP, and mail
  does not go through it.
- `tls` wraps a dialled socket with a context that checks the certificate against the
  name (the system's trust, or the test's through `egress.Network`); a context that
  does not check names is refused. There is no "insecure" option. The caller shakes
  hands (`do_handshake`) once it holds the wrapped socket, so a cut reaches the
  handshake too (review R9a-2).

Errors are fixed words (`EgressBlocked.reason`) or the two classes below; none carries
the host or anything a server said.
"""

import ipaddress
import socket
import ssl
import time
from collections.abc import Callable
from dataclasses import dataclass, replace
from functools import cache

from app.core import egress
from app.core.egress import EgressBlocked, EgressRules, IPAddress, Network, Resolver
from app.core.egress_allowance import PrivateAllowance, host_key

MAIL_PORTS = frozenset({993, 143, 465, 587})
MAX_ADDRESSES = 4  # of a name's checked answers, the first tried (review R9a-1)
_NO_PRIVATE = EgressRules(allow_private=False, allow_http=False)


class TcpTimeout(Exception):
    """Resolving or connecting took longer than allowed."""


class TcpUnreachable(Exception):
    """The name did not resolve, or no checked address took the connection."""


@dataclass(frozen=True, slots=True)
class TcpRules:
    ports: frozenset[int]
    allowance: PrivateAllowance

    def listed(self, host: str, address: IPAddress | None) -> bool:
        """Whether the operator listed the host, by name or by a network holding the
        address it is written as."""
        if host_key(host) in self.allowance.hosts:
            return True
        return address is not None and any(
            address.version == n.version and address in n for n in self.allowance.networks
        )


@dataclass(frozen=True, slots=True)
class Checked:
    """A host's checked addresses, in the resolver's order; `dial` tries them in turn
    and nothing else. `host` stays the name, for TLS (SNI and the certificate)."""

    addresses: tuple[IPAddress, ...]
    host: str
    port: int

    @property
    def address(self) -> IPAddress:
        return self.addresses[0]


def ip(value: str) -> IPAddress:
    return ipaddress.ip_address(value)


def network(*, resolver: Resolver | None = None) -> Network:
    """The network in use: the system's, or the one a test set on `egress`. With
    `resolver`, the system's resolver is replaced by it (mail resolves in its own
    threads, never in the event loop's default pool: review R9a-4)."""
    used = egress._network
    if resolver is not None and used.resolver is egress._system_resolver:
        return replace(used, resolver=resolver)
    return used


def _plain_host(host: str) -> bool:
    return (
        0 < len(host) <= 253
        and host.isascii()
        and all(c.isprintable() and not c.isspace() for c in host)
    )


async def resolve_checked(
    host: str, port: int, rules: TcpRules, network: Network, seconds: float
) -> Checked:
    """`host` resolved on the event loop, every answer judged; raises `EgressBlocked`
    (reason `host`, `port`, or the address's), `TcpTimeout` or `TcpUnreachable`."""
    if not _plain_host(host):
        raise EgressBlocked("host")
    bare = host.strip("[]")
    listed = rules.listed(bare, egress.literal_address(bare))
    if not 0 < port < 65536 or (port not in rules.ports and not listed):
        raise EgressBlocked("port")
    addresses = await egress.checked_addresses(
        rules.allowance.rules(_NO_PRIVATE),
        network,
        bare,
        port,
        seconds,
        TcpTimeout,
        TcpUnreachable,
    )
    return Checked(tuple(addresses[:MAX_ADDRESSES]), bare, port)


def dial(
    checked: Checked,
    seconds: float,
    *,
    until: float | None = None,
    hold: Callable[[socket.socket], None] | None = None,
) -> socket.socket:
    """Connect to the first checked address that answers (in a thread: this blocks),
    each connect within `seconds` and all before `until` (`time.monotonic`). `hold`
    takes each socket before it connects (it may raise to end the dial: the socket is
    then the holder's to close). The socket keeps `seconds` as its timeout for every
    later operation."""
    timed_out = False
    for address in checked.addresses[:MAX_ADDRESSES]:
        left = seconds if until is None else min(seconds, until - time.monotonic())
        if left <= 0:
            raise TcpTimeout("the call's time is over")
        family = socket.AF_INET6 if address.version == 6 else socket.AF_INET
        sock = socket.socket(family, socket.SOCK_STREAM)
        if hold is not None:
            hold(sock)
        try:
            sock.settimeout(left)
            sock.connect((str(address), checked.port))
        except TimeoutError:
            sock.close()
            timed_out = True
            continue
        except OSError:
            sock.close()
            continue
        sock.settimeout(seconds)
        return sock
    if timed_out:
        raise TcpTimeout("connecting timed out")
    raise TcpUnreachable("no address took the connection")


@cache
def _system_context() -> ssl.SSLContext:
    return ssl.create_default_context()


def tls(sock: socket.socket, host: str, network: Network) -> ssl.SSLSocket:
    """`sock` wrapped in TLS for `host`, the handshake not yet made: the caller calls
    `do_handshake()` (in a thread: it blocks, bounded by the socket's timeout and the
    cut); the certificate is always checked against the name."""
    context = network.ssl_context or _system_context()
    if not context.check_hostname or context.verify_mode != ssl.CERT_REQUIRED:
        raise ValueError("a TLS context for mail must check certificates and names")
    return context.wrap_socket(sock, server_hostname=host, do_handshake_on_connect=False)
