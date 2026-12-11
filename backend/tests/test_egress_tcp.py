"""The guarded TCP egress for mail (plan M11 decision 14, Task 9a): names are resolved
and every answer checked on the event loop, the thread dials exactly the checked
address (no second resolution, so no rebinding), only mail ports unless the operator
lists the host, and TLS always checks the certificate against the name."""

import asyncio
import socket
import ssl
from collections.abc import Iterator

import pytest

from app.core import egress_tcp
from app.core.egress import EgressBlocked, Network
from app.core.egress_allowance import parse_allowance
from app.core.egress_tcp import Checked, TcpRules, TcpTimeout, TcpUnreachable

MAIL = TcpRules(egress_tcp.MAIL_PORTS, parse_allowance(""))
LISTED = TcpRules(egress_tcp.MAIL_PORTS, parse_allowance("imap.test,10.0.0.0/8"))


def _names(table: dict[str, list[str]]) -> Network:
    async def resolve(host: str, port: int) -> list[str]:
        found = table.get(host)
        if found is None:
            raise OSError("unknown name")
        return found

    return Network(resolver=resolve)


SYSTEM = Network()  # literals only: getaddrinfo reads them without asking anyone


@pytest.mark.parametrize(
    "host",
    [
        "127.0.0.1",
        "10.1.2.3",
        "192.168.0.10",
        "::1",
        "::ffff:127.0.0.1",
        "::ffff:169.254.169.254",
        "64:ff9b::a9fe:a9fe",
        "::ffff:0:7f00:1",  # IPv4-translated (SIIT), review R9a-6
        "::ffff:0:a00:5",
        "169.254.169.254",
        "2130706433",
        "0x7f.1",
    ],
)
async def test_a_private_address_is_never_dialled(host: str) -> None:
    with pytest.raises(EgressBlocked):
        await egress_tcp.resolve_checked(host, 993, MAIL, SYSTEM, 5.0)


async def test_a_name_resolving_privately_or_to_metadata_is_never_dialled() -> None:
    network = _names(
        {
            "inside.test": ["127.0.0.1"],
            "mixed.test": ["93.184.216.34", "10.0.0.7"],
            "imap.test": ["169.254.169.254"],
        }
    )
    for host in ("inside.test", "mixed.test"):
        with pytest.raises(EgressBlocked):
            await egress_tcp.resolve_checked(host, 993, MAIL, network, 5.0)
    with pytest.raises(EgressBlocked):  # listed, yet metadata stays refused
        await egress_tcp.resolve_checked("imap.test", 993, LISTED, network, 5.0)


async def test_a_listed_host_may_be_private() -> None:
    network = _names({"imap.test": ["127.0.0.1"]})
    checked = await egress_tcp.resolve_checked("imap.test", 993, LISTED, network, 5.0)
    assert checked == Checked((egress_tcp.ip("127.0.0.1"),), "imap.test", 993)


@pytest.fixture
def listener() -> Iterator[socket.socket]:
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.bind(("127.0.0.1", 0))
    server.listen(4)
    yield server
    server.close()


async def test_the_checked_address_is_the_dialled_one(
    listener: socket.socket, monkeypatch: pytest.MonkeyPatch
) -> None:
    port = listener.getsockname()[1]
    answers = [["127.0.0.1"], ["10.9.9.9"]]
    asked: list[str] = []

    async def rebinding(host: str, port: int) -> list[str]:
        asked.append(host)
        return answers[len(asked) - 1]

    rules = TcpRules(egress_tcp.MAIL_PORTS, parse_allowance("rebind.test"))
    checked = await egress_tcp.resolve_checked(
        "rebind.test", port, rules, Network(resolver=rebinding), 5.0
    )

    def no_names(*args: object, **kwargs: object) -> object:
        raise AssertionError("dial resolved a name")

    monkeypatch.setattr(socket, "getaddrinfo", no_names)
    sock = await asyncio.to_thread(egress_tcp.dial, checked, 5.0)
    try:
        assert sock.getpeername() == ("127.0.0.1", port)
        assert asked == ["rebind.test"]
    finally:
        sock.close()


async def test_only_mail_ports_unless_the_host_is_allowed() -> None:
    network = _names({"public.test": ["93.184.216.34"], "imap.test": ["127.0.0.1"]})
    for port in (993, 143, 465, 587):
        checked = await egress_tcp.resolve_checked("public.test", port, MAIL, network, 5.0)
        assert checked.port == port
    for port in (6379, 25, 80, 443, 0, 65536, -1):
        with pytest.raises(EgressBlocked) as refused:
            await egress_tcp.resolve_checked("public.test", port, MAIL, network, 5.0)
        assert refused.value.reason == "port"
    assert (await egress_tcp.resolve_checked("imap.test", 6379, LISTED, network, 5.0)).port == 6379
    listed_network = await egress_tcp.resolve_checked("10.1.2.3", 6379, LISTED, SYSTEM, 5.0)
    assert listed_network.port == 6379
    with pytest.raises(EgressBlocked):  # a listed name is no allowance for another
        await egress_tcp.resolve_checked("public.test", 6379, LISTED, network, 5.0)


@pytest.mark.parametrize("host", ["", "a b.test", "imap.test\r\nx", "x" * 254, "imap.test\x00"])
async def test_a_malformed_host_is_refused_before_it_is_resolved(host: str) -> None:
    async def never(host: str, port: int) -> list[str]:
        raise AssertionError("resolved")

    with pytest.raises(EgressBlocked) as refused:
        await egress_tcp.resolve_checked(host, 993, MAIL, Network(resolver=never), 5.0)
    assert refused.value.reason == "host"


async def test_resolution_failures_are_their_own_errors() -> None:
    async def slow(host: str, port: int) -> list[str]:
        await asyncio.Event().wait()
        return []

    with pytest.raises(TcpTimeout):
        await egress_tcp.resolve_checked("slow.test", 993, MAIL, Network(resolver=slow), 0.1)
    with pytest.raises(TcpUnreachable):
        await egress_tcp.resolve_checked("gone.test", 993, MAIL, _names({}), 5.0)


async def test_a_refused_connection_is_unreachable(listener: socket.socket) -> None:
    port = listener.getsockname()[1]
    listener.close()
    checked = Checked((egress_tcp.ip("127.0.0.1"),), "imap.test", port)
    with pytest.raises(TcpUnreachable):
        await asyncio.to_thread(egress_tcp.dial, checked, 5.0)


def test_tls_refuses_a_context_that_does_not_check_names() -> None:
    loose = ssl.create_default_context()
    loose.check_hostname = False
    left, right = socket.socketpair()
    try:
        with pytest.raises(ValueError):
            egress_tcp.tls(left, "imap.test", Network(ssl_context=loose))
    finally:
        left.close()
        right.close()


async def test_every_answer_is_judged_but_four_are_kept() -> None:
    """Review R9a-1: the resolver's answers are all checked, only the first
    `MAX_ADDRESSES` are dialled."""
    public = [f"93.184.216.{n}" for n in range(1, 11)]
    network = _names({"many.test": public, "late.test": [*public, "10.0.0.1"]})
    checked = await egress_tcp.resolve_checked("many.test", 993, MAIL, network, 5.0)
    assert checked.addresses == tuple(egress_tcp.ip(a) for a in public[: egress_tcp.MAX_ADDRESSES])
    with pytest.raises(EgressBlocked):  # the eleventh answer still blocks the name
        await egress_tcp.resolve_checked("late.test", 993, MAIL, network, 5.0)


async def test_a_dial_past_its_end_or_refused_by_its_holder_tries_nothing(
    listener: socket.socket,
) -> None:
    """Review R9a-1: the connects share one end, and the holder sees each socket first."""
    checked = Checked((egress_tcp.ip("127.0.0.1"),), "imap.test", listener.getsockname()[1])
    with pytest.raises(TcpTimeout):
        await asyncio.to_thread(egress_tcp.dial, checked, 5.0, until=0.0)
    held: list[socket.socket] = []

    def refuse(sock: socket.socket) -> None:
        held.append(sock)
        raise RuntimeError("the call is over")

    with pytest.raises(RuntimeError):
        await asyncio.to_thread(egress_tcp.dial, checked, 5.0, hold=refuse)
    assert len(held) == 1
    with pytest.raises(OSError):
        held[0].getpeername()  # never connected
    held[0].close()
