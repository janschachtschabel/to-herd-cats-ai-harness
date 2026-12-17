"""The address and URL checks of the egress guard (`egress.py`, whose docstring says
what is allowed): which addresses may be dialled, how a base URL is judged when it is
written, and the target checked again when a request is sent. Pure: no network."""

import ipaddress
import socket
from collections.abc import Iterable
from dataclasses import dataclass
from urllib.parse import urlsplit

type IPAddress = ipaddress.IPv4Address | ipaddress.IPv6Address
type IPNetwork = ipaddress.IPv4Network | ipaddress.IPv6Network

_NEVER: tuple[IPNetwork, ...] = tuple(
    ipaddress.ip_network(n)
    for n in (
        "0.0.0.0/8",
        "169.254.0.0/16",  # link-local, cloud metadata (169.254.169.254)
        "224.0.0.0/4",  # multicast
        "240.0.0.0/4",  # reserved, broadcast
        "100.100.100.200/32",  # Alibaba metadata
        "168.63.129.16/32",  # Azure host endpoint
        "::/128",
        "fe80::/10",  # link-local
        "ff00::/8",  # multicast
        "fd00:ec2::254/128",  # AWS metadata over IPv6
    )
)
_NAT64 = (ipaddress.ip_network("64:ff9b::/96"), ipaddress.ip_network("64:ff9b:1::/48"))
_COMPATIBLE = ipaddress.ip_network("::/96")
_TRANSLATED = ipaddress.ip_network("::ffff:0:0:0/96")  # SIIT (RFC 2765), review R9a-6


class EgressBlocked(Exception):  # noqa: N818 (a verdict, not an error class name)
    """The guard refused the target; `reason` is a fixed word, never the target."""

    def __init__(self, reason: str) -> None:
        self.reason = reason
        super().__init__(f"egress blocked: {reason}")


@dataclass(frozen=True, slots=True)
class EgressRules:
    """`private_hosts`/`private_networks`: the operator's allowance for private MCP
    servers (`egress_allowance.py`): names that may resolve to private addresses,
    private networks that may be dialled; never `_NEVER`."""

    allow_private: bool
    allow_http: bool
    private_hosts: frozenset[str] = frozenset()
    private_networks: tuple[IPNetwork, ...] = ()


def embedded_ipv4(address: IPAddress) -> ipaddress.IPv4Address | None:
    if isinstance(address, ipaddress.IPv4Address):
        return None
    if address.ipv4_mapped is not None:
        return address.ipv4_mapped
    if address.sixtofour is not None:
        return address.sixtofour
    if address in _TRANSLATED or any(address in net for net in _NAT64):
        return ipaddress.IPv4Address(int(address) & 0xFFFFFFFF)
    if address in _COMPATIBLE and int(address) > 1:
        return ipaddress.IPv4Address(int(address))
    return None


def check_address(
    address: IPAddress, rules: EgressRules, extra_allowed: Iterable[IPNetwork] = ()
) -> None:
    """Raise unless the rules allow dialling `address`."""
    judged: IPAddress = embedded_ipv4(address) or address
    for candidate in {address, judged}:
        if any(candidate.version == n.version and candidate in n for n in _NEVER):
            raise EgressBlocked("blocked_address")
    allowed = (*extra_allowed, *rules.private_networks)
    if any(judged.version == n.version and judged in n for n in allowed):
        return
    if not judged.is_global and not rules.allow_private:
        raise EgressBlocked("private_address")


def check_base_url(url: str, rules: EgressRules) -> str:
    """The URL without a trailing slash, if the rules allow it as a base URL; checks
    literal addresses and `localhost` names here (names are checked when dialled)."""
    if any(c.isspace() or not c.isprintable() for c in url):
        raise EgressBlocked("url")
    try:
        parts = urlsplit(url)
        port = parts.port
    except ValueError:
        raise EgressBlocked("url") from None
    schemes = {"https", "http"} if rules.allow_http else {"https"}
    if parts.scheme not in schemes:
        raise EgressBlocked("scheme")
    host = parts.hostname
    if not host or "@" in parts.netloc or parts.query or parts.fragment or "?" in url:
        raise EgressBlocked("url")
    bare = host.rstrip(".").lower()
    if bare == "localhost" or bare.endswith(".localhost"):
        if not rules.allow_private and bare not in rules.private_hosts:
            raise EgressBlocked("private_address")
    elif (literal := _literal(host)) is not None:
        check_address(literal, rules)
    netloc = f"[{host}]" if ":" in host else host
    if port is not None:
        netloc += f":{port}"
    return f"{parts.scheme}://{netloc}{parts.path.rstrip('/')}"


def _literal(host: str) -> IPAddress | None:
    """An address written as such, also in the old forms `getaddrinfo` still accepts
    (`2130706433`, `0x7f.1`, `0177.0.0.1`)."""
    try:
        return ipaddress.ip_address(host)
    except ValueError:
        pass
    try:
        return ipaddress.IPv4Address(socket.inet_aton(host))
    except OSError:
        return None


def literal_address(host: str) -> IPAddress | None:
    """`host` as an address if it is written as one (the old forms included)."""
    return _literal(host)


def check_request_target(scheme: str, host: str, rules: EgressRules) -> None:
    """At call time: the scheme, and a host written as an address (with a proxy, the
    proxy resolves names; addresses we can still judge here)."""
    schemes = {"https", "http"} if rules.allow_http else {"https"}
    if scheme not in schemes:
        raise EgressBlocked("scheme")
    if (literal := _literal(host.strip("[]"))) is not None:
        check_address(literal, rules)
