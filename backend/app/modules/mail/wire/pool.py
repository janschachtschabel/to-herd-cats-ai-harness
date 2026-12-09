"""The mail wire's own threads (plan M11 decision 13: hanging servers).

`imaplib` and `smtplib` block, so a call runs in a thread of this pool of `SIZE` (8),
never in the event loop's default pool (a hung server must not take threads the rest
of the app needs). Every socket the call opens is held by its `Line`; once `deadline`
seconds pass, the event loop cuts them (`shutdown(SHUT_RDWR)`), which ends any blocked
read at once, and the call answers `mail.timeout`. The thread ends by itself too: every
socket also has a per-command timeout (`connection.COMMAND_SECONDS`).

What leaves `run` is a fresh `MailFailed` raised outside any handler: no library error,
and so no server text, hangs on it as its cause or context (I9)."""

import asyncio
import logging
import threading
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from typing import Any, Protocol

from app.modules.mail.provider import PROTOCOL, TIMEOUT, MailFailed

logger = logging.getLogger(__name__)

SIZE = 8
GRACE_SECONDS = 2.0  # how long the loop waits for a cut call's thread to end
THREAD_PREFIX = "herd-mail"

_executor: ThreadPoolExecutor | None = None
_running = 0
_count_lock = threading.Lock()


class Cuttable(Protocol):
    def cut(self) -> None: ...

    def close(self) -> None: ...


class Line:
    """The sockets of one call, cut from the event loop and closed by the thread."""

    def __init__(self) -> None:
        self._held: list[Cuttable] = []
        self._lock = threading.Lock()
        self._cut = False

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


def _counted[T](fn: Callable[[Line], T], line: Line) -> T:
    global _running
    with _count_lock:
        _running += 1
    try:
        return fn(line)
    finally:
        line.close()
        with _count_lock:
            _running -= 1


def _retrieved(future: "asyncio.Future[Any]") -> None:
    if not future.cancelled():
        future.exception()


def _fresh(exc: BaseException) -> MailFailed:
    if isinstance(exc, MailFailed):
        return exc.fresh()
    logger.warning("mail.wire_failed", extra={"error": type(exc).__name__})
    return MailFailed(PROTOCOL)


async def run[T](fn: Callable[[Line], T], *, deadline: float) -> T:
    line = Line()
    future = asyncio.get_running_loop().run_in_executor(executor(), _counted, fn, line)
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
