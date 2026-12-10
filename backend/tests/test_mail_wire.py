"""The mail wire against hostile servers (plan M11 Task 9a; review focus 3): the IMAP
and SMTP stubs (`tests/support/imap_stub.py`, `smtp_stub.py`) with TLS from the start
or after STARTTLS. Deadlines are injected in tenths of a second; a test asserts that a
thread ended and a socket closed, never how long anything took."""

import asyncio
import base64
import logging
import socket
import ssl
import threading
from pathlib import Path

import pytest
from pydantic import SecretStr, ValidationError

from app.core import egress
from app.core.config import Settings
from app.core.egress import Network
from app.modules.mail import remote_ids
from app.modules.mail.mime_bounded import MailBusy
from app.modules.mail.provider import Access, Endpoint, MailFailed, MailProvider, NotAuthorized
from app.modules.mail.remote_ids import InvalidRemoteId
from app.modules.mail.wire import pool
from app.modules.mail.wire.bounded import CountingSocket
from app.modules.mail.wire.imap_provider import ImapProvider
from tests.factories_mail import PASSWORD, USER, MailStubs, mail_access, resolve_mail_names
from tests.support.mail_line_stub import MARKER, LineStub, until

UNRELATED_CA = Path(__file__).parent / "support" / "unrelated_ca.pem"


async def _failed(access: Access, provider: MailProvider | None = None) -> MailFailed:
    with pytest.raises(MailFailed) as caught:
        await (provider or ImapProvider()).check(access)
    return caught.value


def _ended(stub: LineStub) -> bool:
    return until(lambda: stub.state.ended == stub.state.connections, stub.state.ended_event)


@pytest.mark.parametrize("security", ["tls", "starttls"])
async def test_a_check_signs_in_to_both_servers_and_looks_at_the_inbox(
    mail_egress: MailStubs, security: str
) -> None:
    await ImapProvider().check(mail_access(mail_egress, imap=security, smtp=security))  # type: ignore[arg-type]
    lines = mail_egress.imap[security].state.lines()
    imap = [line.split(b" ", 1)[1] for line in lines if b" " in line]
    assert b"AUTHENTICATE PLAIN" in imap and b"EXAMINE INBOX" in imap and b"LOGOUT" in imap
    smtp = mail_egress.smtp[security].state.lines()
    assert smtp[0].startswith(b"ehlo ") and smtp[-1].lower() == b"quit"
    assert any(line.startswith(b"AUTH PLAIN ") for line in smtp)
    assert (b"STARTTLS" in imap) == (security == "starttls")
    assert pool.running() == 0


@pytest.mark.parametrize("host", ["private.test", "metadata.test", "127.0.0.1", "::ffff:127.0.0.1"])
async def test_a_private_address_is_never_dialled(mail_egress: MailStubs, host: str) -> None:
    failed = await _failed(mail_access(mail_egress, imap_host=host))
    assert (failed.code, failed.part) == ("mail.blocked", "imap")
    failed = await _failed(mail_access(mail_egress, smtp_host=host))
    assert (failed.code, failed.part) == ("mail.blocked", "smtp")
    assert mail_egress.imap["tls"].state.connections == 0
    assert mail_egress.smtp["tls"].state.connections == 0


async def test_only_mail_ports_unless_the_host_is_allowed(
    mail_egress: MailStubs, monkeypatch: pytest.MonkeyPatch
) -> None:
    from app.core.config import get_settings

    monkeypatch.setattr(get_settings(), "mail_allowed_hosts", "smtp.test")
    failed = await _failed(mail_access(mail_egress))  # the stub's own port is no mail port
    assert (failed.code, failed.part) == ("mail.blocked", "imap")
    assert mail_egress.imap["tls"].state.connections == 0


async def test_starttls_withheld_sends_no_password(mail_egress: MailStubs) -> None:
    imap, smtp = mail_egress.imap["starttls"], mail_egress.smtp["starttls"]
    imap.state.modes.add("no_starttls")
    failed = await _failed(mail_access(mail_egress, imap="starttls"))
    assert (failed.code, failed.part) == ("mail.tls_required", "imap")
    smtp.state.modes.add("no_starttls")
    failed = await _failed(mail_access(mail_egress, smtp="starttls"))
    assert (failed.code, failed.part) == ("mail.tls_required", "smtp")
    imap.state.modes = {"preauth"}  # a PREAUTH in plain text would skip TLS
    failed = await _failed(mail_access(mail_egress, imap="starttls"))
    assert (failed.code, failed.part) == ("mail.tls_required", "imap")
    secret = base64.b64encode(f"\0{USER}\0{PASSWORD}".encode())
    for stub in (imap, smtp):
        assert not any(b"AUTH" in line.upper() for line in stub.state.lines())
        assert secret not in stub.state.wire() and PASSWORD.encode() not in stub.state.wire()


async def test_a_wrong_certificate_is_tls(
    mail_egress: MailStubs, monkeypatch: pytest.MonkeyPatch
) -> None:
    def unsigned(stub: LineStub) -> bool:
        return not any(b"AUTH" in line.upper() for line in stub.state.lines())

    failed = await _failed(mail_access(mail_egress, imap_host="wrong.test"))
    assert (failed.code, failed.part) == ("mail.tls", "imap")
    assert unsigned(mail_egress.imap["tls"])
    failed = await _failed(mail_access(mail_egress, smtp="starttls", smtp_host="wrong.test"))
    assert (failed.code, failed.part) == ("mail.tls", "smtp")
    assert unsigned(mail_egress.smtp["starttls"])
    untrusted = Network(
        resolver=resolve_mail_names, ssl_context=ssl.create_default_context(cafile=UNRELATED_CA)
    )
    monkeypatch.setattr(egress, "_network", untrusted)
    failed = await _failed(mail_access(mail_egress, imap="starttls"))
    assert (failed.code, failed.part) == ("mail.tls", "imap")
    assert unsigned(mail_egress.imap["starttls"])


async def test_the_security_of_an_endpoint_is_explicit_not_derived_from_the_port(
    mail_egress: MailStubs,
) -> None:
    with pytest.raises(TypeError):
        Endpoint("imap.test", 993)  # type: ignore[call-arg]
    with pytest.raises(ValueError):
        Endpoint("imap.test", 993, "ssl")  # type: ignore[arg-type]
    # TLS at once against a server that waits for STARTTLS: no plain text is spoken
    plain_first = mail_access(mail_egress, imap="tls", imap_port=mail_egress.imap["starttls"].port)
    failed = await _failed(plain_first)
    assert (failed.code, failed.part) == ("mail.tls", "imap")
    # STARTTLS against a server in TLS from the start: nothing comes, the call times out
    tls_first = mail_access(mail_egress, imap="starttls", imap_port=mail_egress.imap["tls"].port)
    failed = await _failed(tls_first, ImapProvider(call_seconds=0.3))
    assert (failed.code, failed.part) == ("mail.timeout", None)
    for stub in mail_egress.all():
        assert not any(b"AUTH" in line.upper() for line in stub.state.lines())
    assert pool.running() == 0


async def test_the_password_is_sent_as_authenticate_plain_never_as_a_quoted_login(
    mail_egress: MailStubs,
) -> None:
    await ImapProvider().check(mail_access(mail_egress))
    imap = mail_egress.imap["tls"].state.lines()
    asked = next(i for i, line in enumerate(imap) if line.endswith(b"AUTHENTICATE PLAIN"))
    assert base64.b64decode(imap[asked + 1]) == f"\0{USER}\0{PASSWORD}".encode()
    assert not any(b"LOGIN" in line.upper().split(b" ")[1:2] for line in imap)
    smtp = mail_egress.smtp["tls"].state.lines()
    auth = next(line for line in smtp if line.startswith(b"AUTH PLAIN "))
    assert base64.b64decode(auth.split(b" ")[2]) == f"\0{USER}\0{PASSWORD}".encode()
    for stub in mail_egress.all():
        assert PASSWORD.encode() not in stub.state.wire()


async def test_a_wrong_password_is_not_authorized(mail_egress: MailStubs) -> None:
    failed = await _failed(mail_access(mail_egress, password="wrong"))
    assert isinstance(failed, NotAuthorized)
    assert (failed.code, failed.part) == ("mail.auth_failed", "imap")
    mail_egress.smtp["tls"].state.users["anna@example.test"] = "other"
    failed = await _failed(mail_access(mail_egress))
    assert isinstance(failed, NotAuthorized) and failed.part == "smtp"
    with pytest.raises(NotAuthorized):  # a NUL would end the user name early: never sent
        await ImapProvider().check(mail_access(mail_egress, password="a\0b"))


@pytest.mark.parametrize(
    ("part", "mode", "code"),
    [
        ("imap", "no_plain", "mail.auth_unsupported"),
        ("imap", "auth_bad", "mail.auth_unsupported"),
        ("imap", "auth_unavailable", "mail.unreachable"),
        ("smtp", "no_plain", "mail.auth_unsupported"),
        ("smtp", "auth_504", "mail.auth_unsupported"),
        ("smtp", "auth_454", "mail.unreachable"),
    ],
)
async def test_a_refusal_that_is_no_wrong_password_says_so(
    mail_egress: MailStubs, part: str, mode: str, code: str
) -> None:
    """Review R9a-5: only a refusal of the credentials is `mail.auth_failed`; a server
    without PLAIN, or answering BAD or 504, is `mail.auth_unsupported`; a temporary
    one (`NO [UNAVAILABLE]`, 454) is `mail.unreachable`."""
    stub = mail_egress.imap["tls"] if part == "imap" else mail_egress.smtp["tls"]
    stub.state.modes.update({mode, "marker"})
    failed = await _failed(mail_access(mail_egress))
    assert not isinstance(failed, NotAuthorized)
    assert (failed.code, failed.part) == (code, part)
    assert MARKER not in repr(failed) and MARKER not in str(failed)
    if mode == "no_plain":  # refused before the password goes out
        assert not any(b"AUTH" in line.upper() for line in stub.state.lines())
    assert pool.running() == 0


@pytest.mark.parametrize("part", ["imap", "smtp"])
@pytest.mark.parametrize("security", ["tls", "starttls"])
async def test_a_silent_server_ends_and_its_thread_with_it(
    mail_egress: MailStubs, part: str, security: str
) -> None:
    stubs = mail_egress.imap if part == "imap" else mail_egress.smtp
    stub = stubs[security]
    stub.state.modes.add("silent")
    access = mail_access(mail_egress, imap=security, smtp=security)  # type: ignore[arg-type]
    failed = await _failed(access, ImapProvider(call_seconds=0.2, command_seconds=30.0))
    assert failed.code == "mail.timeout"
    assert pool.running() == 0  # the thread is out of the call
    assert stub.state.connections == 1 and _ended(stub)  # the socket was closed


@pytest.mark.parametrize("mode", ["flood", "endless_line"])
@pytest.mark.parametrize("part", ["imap", "smtp"])
async def test_bytes_beyond_the_calls_bound_end_as_protocol(
    mail_egress: MailStubs, part: str, mode: str
) -> None:
    stub = (mail_egress.imap if part == "imap" else mail_egress.smtp)["tls"]
    stub.state.modes.add(mode)
    failed = await _failed(mail_access(mail_egress), ImapProvider(call_seconds=10.0))
    assert (failed.code, failed.part) == ("mail.protocol", part)
    assert pool.running() == 0 and _ended(stub)


def test_the_counting_socket_reads_no_more_than_one_byte_past_its_bound() -> None:
    left, right = socket.socketpair()
    try:
        right.sendall(b"x" * 10)
        counting = CountingSocket(left, 10)
        reader = counting.makefile("rb")
        assert reader.read(10) == b"x" * 10  # the bound itself is read
        right.sendall(b"y" * 100_000)
        with pytest.raises(MailFailed) as caught:
            reader.read(1)
        assert caught.value.code == "mail.protocol"
        assert counting.received == 11 and counting.failure == "mail.protocol"
    finally:
        left.close()
        right.close()


async def test_a_literal_larger_than_asked_is_refused_before_it_is_read(
    mail_egress: MailStubs,
) -> None:
    mail_egress.imap["tls"].state.modes.add("literal")
    # a client that read the literal would wait for it until its deadline: timeout
    failed = await _failed(mail_access(mail_egress), ImapProvider(call_seconds=10.0))
    assert (failed.code, failed.part) == ("mail.protocol", "imap")
    assert pool.running() == 0


def _no_server_text(failure: BaseException) -> None:
    assert failure.__cause__ is None and failure.__context__ is None
    for text in (str(failure), repr(failure), *map(str, failure.args)):
        assert MARKER not in text


@pytest.mark.parametrize(
    ("modes", "imap", "smtp", "password"),
    [
        ({"marker"}, "tls", "tls", "wrong"),
        ({"marker", "no_starttls"}, "starttls", "starttls", PASSWORD),
        ({"marker", "preauth"}, "starttls", "tls", PASSWORD),
        ({"marker", "literal"}, "tls", "tls", PASSWORD),
    ],
)
async def test_no_server_text_reaches_an_error(
    mail_egress: MailStubs,
    caplog: pytest.LogCaptureFixture,
    modes: set[str],
    imap: str,
    smtp: str,
    password: str,
) -> None:
    for stub in mail_egress.all():
        stub.state.modes |= modes
    caplog.set_level(logging.DEBUG)
    access = mail_access(mail_egress, imap=imap, smtp=smtp, password=password)  # type: ignore[arg-type]
    failed = await _failed(access, ImapProvider(call_seconds=10.0))
    _no_server_text(failed)
    mail_egress.imap[imap].state.modes = set()  # now the SMTP side refuses
    mail_egress.imap[imap].state.users[USER] = password
    if password == "wrong":
        failed = await _failed(access, ImapProvider(call_seconds=10.0))
        assert failed.part == "smtp"
        _no_server_text(failed)
    assert MARKER not in caplog.text


async def test_a_hung_thread_does_not_use_the_default_pool() -> None:
    assert pool.executor()._max_workers == pool.SIZE == 8
    held = threading.Event()
    names: list[str] = []

    def hang(line: pool.Line) -> None:
        names.append(threading.current_thread().name)
        held.wait(10)

    calls = [asyncio.create_task(pool.run(hang, deadline=30.0)) for _ in range(pool.SIZE)]
    try:
        for _ in range(100):
            if pool.running() == pool.SIZE:
                break
            await asyncio.sleep(0.01)
        assert pool.running() == pool.SIZE
        # the wire's threads are all taken, the event loop's own pool still answers
        loop = asyncio.get_running_loop()
        assert await loop.run_in_executor(None, lambda: "free") == "free"
        assert all(name.startswith(pool.THREAD_PREFIX) for name in names)
    finally:
        held.set()
        await asyncio.gather(*calls)
    assert pool.running() == 0


async def test_a_cut_call_answers_timeout_and_its_thread_ends() -> None:
    left, right = socket.socketpair()
    try:

        def blocked(line: pool.Line) -> bytes:
            counting = CountingSocket(left, 1024)
            line.hold(counting)
            return counting.recv(10)

        with pytest.raises(MailFailed) as caught:
            await pool.run(blocked, deadline=0.2)
        assert caught.value.code == "mail.timeout"
        assert pool.running() == 0 and left.fileno() == -1
    finally:
        left.close()
        right.close()


async def test_beyond_the_threads_and_their_queue_a_call_is_busy() -> None:
    """Review R9a-3: at most `QUEUE` calls wait behind the `SIZE` threads."""
    held = threading.Event()

    def hang(line: pool.Line) -> None:
        held.wait(20)

    calls = [
        asyncio.create_task(pool.run(hang, deadline=30.0)) for _ in range(pool.SIZE + pool.QUEUE)
    ]
    try:
        for _ in range(100):
            if pool.running() == pool.SIZE:
                break
            await asyncio.sleep(0.01)
        with pytest.raises(MailBusy):
            await pool.run(hang, deadline=30.0)
        with pytest.raises(MailBusy):
            await pool.lookup("imap.test", 993)
    finally:
        held.set()
        await asyncio.gather(*calls)
    assert pool.running() == 0
    await pool.run(lambda line: None, deadline=5.0)  # every place is free again


async def test_names_are_looked_up_in_the_wire_s_threads_within_the_call(
    mail_stubs: MailStubs, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Review R9a-4: the system's resolver runs in the wire's own threads (never the
    event loop's default pool), and a lookup that hangs ends with the call."""
    threads: list[str] = []
    release = threading.Event()

    def hanging(host: str, port: int, *args: object, **kwargs: object) -> object:
        threads.append(threading.current_thread().name)
        release.wait(20)
        raise socket.gaierror("no answer")

    monkeypatch.setattr(egress, "_network", Network())  # the system's resolver
    monkeypatch.setattr(socket, "getaddrinfo", hanging)
    try:
        failed = await _failed(
            mail_access(mail_stubs, imap_port=993, smtp_port=465),
            ImapProvider(call_seconds=0.2, command_seconds=30.0),
        )
        assert (failed.code, failed.part) == ("mail.timeout", "imap")
        assert threads and all(name.startswith(pool.THREAD_PREFIX) for name in threads)
    finally:
        release.set()
    for _ in range(50):
        if pool.idle():
            break
        await asyncio.sleep(0.1)
    assert pool.idle()


def test_the_allowance_setting_is_checked() -> None:
    with pytest.raises(ValidationError):
        Settings(mail_allowed_hosts="8.8.8.0/24")  # type: ignore[call-arg]
    with pytest.raises(ValidationError):
        Settings(mail_allowed_hosts="not a host")  # type: ignore[call-arg]
    assert Settings(mail_allowed_hosts="mail.intern, 10.0.0.0/8").mail_allowed_hosts  # type: ignore[call-arg]


def test_the_password_stays_out_of_reprs() -> None:
    access = Access(kind="imap", username=USER, secret=SecretStr(PASSWORD))
    assert PASSWORD not in repr(access) and PASSWORD not in str(access)


@pytest.mark.parametrize(
    "value",
    [
        "",
        "1",
        "1-",
        "-1",
        "0-1",
        "1-0",
        "01-1",
        "1-01",
        "1-2\r\nA1 STORE",
        "1-2\n",
        "1-2 ",
        " 1-2",
        "4294967296-1",
        "1-4294967296",
        "12345678901-1",
        "１-２",
        "1-2-3",
        "+1-2",
        b"1-2",
        12,
        None,
    ],
)
def test_ids_of_any_other_form_are_refused(value: object) -> None:
    with pytest.raises(InvalidRemoteId):
        remote_ids.imap(value)


def test_ids_of_the_fixed_forms_are_read() -> None:
    assert remote_ids.imap("4294967295-1") == (4294967295, 1)
    assert remote_ids.imap(remote_ids.imap_id(7, 42)) == (7, 42)
    assert remote_ids.gmail("18c2f0a9b3d4e5f6") == "18c2f0a9b3d4e5f6"
    assert remote_ids.attachment("0") == 0 and remote_ids.attachment("99") == 99
    for bad in ("", "G1", "ABC", "a" * 33, "18c\n", "18c ", "x/../y"):
        with pytest.raises(InvalidRemoteId):
            remote_ids.gmail(bad)
    for bad in ("", "100", "00", "01", "-1", "1\n", "٣"):
        with pytest.raises(InvalidRemoteId):
            remote_ids.attachment(bad)
    with pytest.raises(ValueError):
        remote_ids.imap_id(0, 1)


async def test_a_cancelled_call_cuts_its_sockets() -> None:
    left, right = socket.socketpair()
    started = threading.Event()
    try:

        def blocked(line: pool.Line) -> bytes:
            counting = CountingSocket(left, 1024)
            line.hold(counting)
            started.set()
            return counting.recv(10)

        call = asyncio.create_task(pool.run(blocked, deadline=30.0))
        await asyncio.to_thread(started.wait, 5)
        call.cancel()
        with pytest.raises(asyncio.CancelledError):
            await call
        for _ in range(100):  # the thread ends once the cut wakes its read
            if pool.running() == 0:
                break
            await asyncio.sleep(0.01)
        assert pool.running() == 0 and left.fileno() == -1
    finally:
        left.close()
        right.close()
