"""The mail wire's own threads (plan M11 decision 13: hanging servers).

`imaplib` and `smtplib` block, so a call runs in a thread of this pool of `SIZE` (8),
never in the event loop's default pool (a hung server must not take threads the rest
of the app needs). Every socket the call opens is held by its `Line`; once `deadline`
seconds pass, the event loop cuts them (`shutdown(SHUT_RDWR)`), which ends any blocked
read at once, and the call answers `mail.timeout`. The thread ends by itself too: every
socket also has a per-command timeout (`connection.COMMAND_SECONDS`).

- A `Line` knows its call's end (`until`, monotonic): a dial gives all its addresses
  that one time (`egress_tcp.dial`), and holds each socket before it connects, so the
  cut ends a connect too (review R9a-1).
- A call whose deadline passed while it waited for a thread never starts (R9a-3); at
  most `QUEUE` (8) calls and lookups wait behind the `SIZE` threads, beyond that a call
  is refused at once, `mail.busy` (`mime_bounded.MailBusy`, the gate's answer).
- `lookup` resolves a name in these threads, never in the event loop's default pool
  (R9a-4); its caller bounds the wait (`egress.checked_addresses`), and the thread is
  counted like a call until the system's resolver gives up.

What leaves `run` is a fresh `MailFailed` raised outside any handler: no library error,
and so no server text, hangs on it as its cause or context (I9)."""

import asyncio
import logging
import socket
import threading
import time
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from typing import Any, Protocol

from app.modules.mail.mime_bounded import MailBusy
from app.modules.mail.provider import PROTOCOL, TIMEOUT, MailFailed

logger = logging.getLogger(__name__)

SIZE = 8
QUEUE = 8  # calls and lookups waiting for a thread, at most
GRACE_SECONDS = 2.0  # how long the loop waits for a cut call's thread to end
THREAD_PREFIX = "herd-mail"

_executor: ThreadPoolExecutor | None = None
_running = 0
_admitted = 0  # waiting or inside a thread
_count_lock = threading.Lock()


class Cuttable(Protocol):
    def cut(self) -> None: ...

    def close(self) -> None: ...


class Line:
    """The sockets of one call, cut from the event loop and closed by the thread."""

    def __init__(self, until: float | None = None) -> None:
        self.until = until  # the call's end (`time.monotonic`), None: unbounded
        self._held: list[Cuttable] = []
        self._lock = threading.Lock()
        self._cut = False

    @property
    def is_cut(self) -> bool:
        with self._lock:
            return self._cut

    def hold(self, sock: Cuttable) -> None:
        with self._lock:
            self._held.append(sock)
            cut = self._cut
        if cut:
            sock.cut()
            raise MailFailed(TIMEOUT)

    def cut(self) -> None:
        with self._lock:
            self._cut = True
            held = list(self._held)
        for sock in held:
            sock.cut()

    def close(self) -> None:
        with self._lock:
            held, self._held = list(self._held), []
        for sock in held:
            try:
                sock.close()
            except OSError:
                pass


def executor() -> ThreadPoolExecutor:
    global _executor
    if _executor is None:
        _executor = ThreadPoolExecutor(max_workers=SIZE, thread_name_prefix=THREAD_PREFIX)
    return _executor


def running() -> int:
    """How many calls are inside a thread now (tests: none after a call returned)."""
    with _count_lock:
        return _running


def idle() -> bool:
    """Whether no call or lookup waits or runs (tests: all ended)."""
    with _count_lock:
        return _admitted == 0


def _admit() -> None:
    global _admitted
    with _count_lock:
        if _admitted >= SIZE + QUEUE:
            raise MailBusy()
        _admitted += 1


def _done() -> None:
    global _admitted
    with _count_lock:
        _admitted -= 1


def _counted[T](fn: Callable[[Line], T], line: Line) -> T:
    global _running
    try:
        if line.is_cut:  # its call ended while it waited: nothing is dialled for nobody
            raise MailFailed(TIMEOUT)
        with _count_lock:
            _running += 1
        try:
            return fn(line)
        finally:
            line.close()
            with _count_lock:
                _running -= 1
    finally:
        _done()


def _looked_up(host: str, port: int) -> list[str]:
    try:
        infos = socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)
        return [str(info[4][0]) for info in infos]
    finally:
        _done()


async def lookup(host: str, port: int) -> list[str]:
    """The system's resolver in the wire's threads (an `egress.Resolver`)."""
    _admit()
    try:
        future = asyncio.get_running_loop().run_in_executor(executor(), _looked_up, host, port)
    except BaseException:
        _done()
        raise
    future.add_done_callback(_retrieved)
    return await asyncio.shield(future)  # an abandoned wait leaves the thread counted


def _retrieved(future: "asyncio.Future[Any]") -> None:
    if not future.cancelled():
        future.exception()


def _fresh(exc: BaseException) -> MailFailed:
    if isinstance(exc, MailFailed):
        return exc.fresh()
    logger.warning("mail.wire_failed", extra={"error": type(exc).__name__})
    return MailFailed(PROTOCOL)


async def run[T](fn: Callable[[Line], T], *, deadline: float) -> T:
    if deadline <= 0:
        raise MailFailed(TIMEOUT)
    _admit()
    line = Line(time.monotonic() + deadline)
    try:
        future = asyncio.get_running_loop().run_in_executor(executor(), _counted, fn, line)
    except BaseException:
        _done()
        raise
    failure: MailFailed
    try:
        async with asyncio.timeout(deadline):
            return await asyncio.shield(future)
    except TimeoutError:
        if not future.done():
            line.cut()
            await asyncio.wait({future}, timeout=GRACE_SECONDS)
        failure = MailFailed(TIMEOUT)
    except asyncio.CancelledError:
        line.cut()
        future.add_done_callback(_retrieved)
        raise
    except Exception as exc:  # the thread's failure, translated once
        failure = _fresh(exc)
    if future.done():
        _retrieved(future)
    else:
        future.add_done_callback(_retrieved)
    raise failure
