"""Review of M11 Task 9a: proofs of the findings R9a-1..3 (each fails until fixed).

As the task's own tests: deadlines are injected, and a test claims only that a thread
ended or that nothing more was dialled, never how long anything took."""

import asyncio
import ipaddress
import socket
import threading
import types
from typing import Any

import pytest
from pydantic import SecretStr

from app.core import egress_tcp
from app.core.egress import Network
from app.core.egress_tcp import Checked
from app.modules.mail.provider import MailFailed
from app.modules.mail.wire import connection, pool
from app.modules.mail.wire.connection import Reached
from app.modules.mail.wire.imap_provider import ImapProvider
from tests.factories_mail import MailStubs, mail_access


async def _thread_ended() -> bool:
    for _ in range(30):  # a bounded wait, never a measurement
        if pool.running() == 0:
            return True
        await asyncio.sleep(0.1)
    return pool.running() == 0


async def test_a_server_silent_in_the_tls_handshake_is_cut_at_the_deadline(
    mail_egress: MailStubs,
) -> None:
    """R9a-2: `ssl` detaches the socket it wraps before the handshake, and
    `CountingSocket.inner` is still that detached object until the handshake returns:
    the cut at the deadline meets a bad descriptor and ends nothing."""
    listener = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    listener.bind(("127.0.0.1", 0))
    listener.listen(4)
    accepted: list[socket.socket] = []

    def accept() -> None:
        try:
            accepted.append(listener.accept()[0])  # takes the connection, says nothing
        except OSError:
            pass

    threading.Thread(target=accept, daemon=True).start()
    access = mail_access(mail_egress, imap="tls", imap_port=listener.getsockname()[1])
    try:
        with pytest.raises(MailFailed) as caught:
            await ImapProvider(call_seconds=0.2, command_seconds=30.0).check(access)
        assert caught.value.code == "mail.timeout"
        assert await _thread_ended()  # the cut ended the handshake and its thread
    finally:
        for sock in accepted:
            sock.close()
        listener.close()
        await _thread_ended()


class _Blackholes:
    """Stands in for the `socket` module in `egress_tcp`: every connect waits (as a
    dropped SYN does) and then times out."""

    def __init__(self) -> None:
        self.attempts = 0
        self.release = threading.Event()
        outer = self

        class Sock:
            def __init__(self, *_: Any) -> None:
                pass

            def settimeout(self, _seconds: float) -> None:
                pass

            def connect(self, _address: Any) -> None:
                outer.attempts += 1
                outer.release.wait(20)
                raise TimeoutError

            def close(self) -> None:
                pass

        self.socket = Sock


async def test_a_dial_tries_no_further_address_once_its_call_has_ended(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """R9a-1: `dial` gives every checked address the whole command time, knows nothing
    of the call's deadline, and the number of addresses is the resolver's: the thread
    goes on dialling long after its call answered `mail.timeout`."""
    holes = _Blackholes()
    shim = types.SimpleNamespace(
        AF_INET=socket.AF_INET,
        AF_INET6=socket.AF_INET6,
        SOCK_STREAM=socket.SOCK_STREAM,
        socket=holes.socket,
    )
    monkeypatch.setattr(egress_tcp, "socket", shim)
    addresses = tuple(ipaddress.ip_address(f"192.0.2.{n}") for n in range(1, 9))
    reached = Reached(
        Checked(addresses, "imap.example", 993), "tls", "anna", SecretStr("pw"), Network(), "imap"
    )

    def work(line: pool.Line) -> None:
        with connection.imap(reached, line, max_bytes=1024, command_seconds=15.0):
            pass

    try:
        with pytest.raises(MailFailed) as caught:
            await pool.run(work, deadline=0.1)
        assert caught.value.code == "mail.timeout"
    finally:
        holes.release.set()  # every connect now times out at once
        assert await _thread_ended()
    assert holes.attempts == 1  # the call was over during the first; no second address


async def test_a_call_that_ended_while_waiting_for_a_thread_never_starts() -> None:
    """R9a-3: a call whose deadline passed while all eight threads were busy stays in
    the executor's queue and runs later (it would dial its server for nobody)."""
    held = threading.Event()
    started: list[str] = []

    def hang(line: pool.Line) -> None:
        held.wait(20)

    def late(line: pool.Line) -> None:
        started.append("ran")

    busy = [asyncio.create_task(pool.run(hang, deadline=30.0)) for _ in range(pool.SIZE)]
    try:
        for _ in range(100):
            if pool.running() == pool.SIZE:
                break
            await asyncio.sleep(0.01)
        assert pool.running() == pool.SIZE
        with pytest.raises(MailFailed) as caught:
            await pool.run(late, deadline=0.1)
        assert caught.value.code == "mail.timeout"
    finally:
        held.set()
        await asyncio.gather(*busy)
    done = asyncio.get_running_loop().run_in_executor(pool.executor(), lambda: None)
    await done  # the queue behind the eight has been worked off
    assert await _thread_ended()
    assert started == []
