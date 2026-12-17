"""The guard on outbound HTTP (plan M5 decision 7; spec 11: every server-side call to
a URL someone configured goes through it).

- Schemes: `https`; `http` too where the rules allow it (connections of kind `local`).
- A base URL carries no credentials, query or fragment (`check_base_url`, at write).
- Addresses: link-local, metadata, unspecified, multicast and reserved addresses are
  never dialled; other non-global addresses (private, loopback, CGNAT, ULA) only where
  the rules allow private targets, or the operator listed the name or the network
  for MCP servers (`HERD_MCP_ALLOWED_HOSTS`, `egress_allowance.py`). IPv6 forms that
  embed an IPv4 address (mapped, compatible, translated, 6to4, NAT64) are judged by that address.
- The name is resolved when the connection is made, inside the HTTP client
  (`GuardedBackend`), and the connection goes to exactly the address checked: a DNS
  answer that changes between a check and the call (rebinding) cannot slip through,
  because there is no separate check. TLS still verifies the name in the URL (SNI).
- Redirects are never followed; proxy and other settings from the environment are
  ignored (a proxy would dial on our behalf, past the guard). Only a proxy the
  operator names for AI calls (`HERD_AI_EGRESS_PROXY`, ruling M5 (a)) is used, for
  connections that are not `local`: it is trusted to dial, and a host written as an
  address is still checked here.
- Two clients: `client` (httpx) for our own calls, `egress_x2.client` (httpx2, the
  library of the OpenAI SDK under Pydantic AI) for model calls; both use the same
  checks (`checked_addresses`, `check_request_target`).
- The address and URL checks themselves are `egress_addresses.py` (pure); the names are
  re-exported here, where every caller imports them.

Tests point the guard at a local stub through `Network` (resolver, trusted TLS
context, extra allowed networks), handed in or set as the module's `_network`; there
is no setting that loosens the rules.
"""

import asyncio
import ipaddress
import socket
import ssl
from collections.abc import Awaitable, Callable, Iterable
from dataclasses import dataclass, field, replace
from typing import Any

import httpcore
import httpx

from app.core.egress_addresses import (
    EgressBlocked as EgressBlocked,
)
from app.core.egress_addresses import (
    EgressRules as EgressRules,
)
from app.core.egress_addresses import (
    IPAddress as IPAddress,
)
from app.core.egress_addresses import (
    IPNetwork as IPNetwork,
)
from app.core.egress_addresses import (
    check_address as check_address,
)
from app.core.egress_addresses import (
    check_base_url as check_base_url,
)
from app.core.egress_addresses import (
    check_request_target as check_request_target,
)
from app.core.egress_addresses import (
    embedded_ipv4 as embedded_ipv4,
)
from app.core.egress_addresses import (
    literal_address as literal_address,
)
from app.core.egress_proxy import ProxyTarget, proxy_for

type Resolver = Callable[[str, int], Awaitable[list[str]]]


async def _system_resolver(host: str, port: int) -> list[str]:
    infos = await asyncio.get_running_loop().getaddrinfo(host, port, type=socket.SOCK_STREAM)
    return [str(info[4][0]) for info in infos]


@dataclass(frozen=True, slots=True)
class Network:
    """How names are resolved and TLS is verified; tests hand in their own."""

    resolver: Resolver = _system_resolver
    ssl_context: ssl.SSLContext | None = None
    extra_allowed: tuple[IPNetwork, ...] = field(default=())


_network = Network()


async def checked_addresses(
    rules: EgressRules,
    network: Network,
    host: str,
    port: int,
    seconds: float | None,
    timeout_error: type[Exception],
    connect_error: type[Exception],
) -> list[IPAddress]:
    """`host` resolved, every answer checked (one forbidden answer blocks the name). The
    two error types are the HTTP core's own, so its client maps them as usual. A name
    the operator listed may resolve to private addresses (`rules.private_hosts`)."""
    if host.rstrip(".").lower() in rules.private_hosts:
        rules = replace(rules, allow_private=True)
    try:
        async with asyncio.timeout(seconds):
            answers = await network.resolver(host, port)
    except TimeoutError:
        raise timeout_error("name resolution timed out") from None
    except OSError:
        raise connect_error("name resolution failed") from None
    addresses: list[IPAddress] = []
    for answer in answers:
        try:
            address = ipaddress.ip_address(answer)
        except ValueError:
            raise EgressBlocked("unresolvable") from None
        check_address(address, rules, network.extra_allowed)
        if address not in addresses:
            addresses.append(address)
    if not addresses:
        raise EgressBlocked("unresolvable")
    return addresses


class GuardedBackend(httpcore.AsyncNetworkBackend):
    """Resolves, checks every answer, and dials only a checked address."""

    def __init__(
        self,
        rules: EgressRules,
        network: Network,
        inner: httpcore.AsyncNetworkBackend | None = None,
    ) -> None:
        self.rules = rules
        self.network = network
        self.inner = inner or httpcore.AnyIOBackend()

    async def connect_tcp(
        self,
        host: str,
        port: int,
        timeout: float | None = None,  # noqa: ASYNC109 (httpcore's interface)
        local_address: str | None = None,
        socket_options: Iterable[Any] | None = None,
    ) -> httpcore.AsyncNetworkStream:
        addresses = await checked_addresses(
            self.rules,
            self.network,
            host,
            port,
            timeout,
            httpcore.ConnectTimeout,
            httpcore.ConnectError,
        )
        failure: httpcore.ConnectError | None = None
        for address in addresses:
            try:
                return await self.inner.connect_tcp(
                    str(address), port, timeout, local_address, socket_options
                )
            except httpcore.ConnectError as exc:
                failure = exc
        assert failure is not None
        raise failure

    async def connect_unix_socket(
        self,
        path: str,
        timeout: float | None = None,  # noqa: ASYNC109 (httpcore's interface)
        socket_options: Iterable[Any] | None = None,
    ) -> httpcore.AsyncNetworkStream:
        raise EgressBlocked("scheme")

    async def sleep(self, seconds: float) -> None:
        await self.inner.sleep(seconds)


class _GuardedTransport(httpx.AsyncHTTPTransport):
    def __init__(self, rules: EgressRules, network: Network, proxy: ProxyTarget | None) -> None:
        context = network.ssl_context or httpx.create_ssl_context(trust_env=True)
        super().__init__(verify=context, trust_env=False)
        # httpx takes no network backend; its pool does. Our pool replaces the one built
        # above (no connection made yet); test_egress proves the guard is in the path.
        self._pool: httpcore.AsyncConnectionPool = (
            httpcore.AsyncHTTPProxy(
                proxy_url=proxy.url,
                proxy_auth=proxy.auth,
                ssl_context=context,
                max_connections=20,
                max_keepalive_connections=5,
            )
            if proxy is not None
            else httpcore.AsyncConnectionPool(
                ssl_context=context,
                network_backend=GuardedBackend(rules, network),
                max_connections=20,
                max_keepalive_connections=5,
            )
        )
        self.rules = rules

    async def handle_async_request(self, request: httpx.Request) -> httpx.Response:
        check_request_target(request.url.scheme, request.url.host, self.rules)
        return await super().handle_async_request(request)


def client(
    rules: EgressRules,
    *,
    timeout: float,
    network: Network | None = None,
    proxy: str | None = None,
) -> httpx.AsyncClient:
    """An HTTP client whose every connection goes through the guard, or, given an
    operator's proxy and a non-local connection, through that proxy."""
    return httpx.AsyncClient(
        transport=_GuardedTransport(rules, network or _network, proxy_for(rules, proxy)),
        timeout=timeout,
        follow_redirects=False,
        trust_env=False,
    )
