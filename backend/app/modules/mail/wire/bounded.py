"""The counting socket (plan M11 decision 13): what `imaplib` and `smtplib` read comes
through it, and a call reads at most its bound; beyond it the call ends with
`mail.protocol` (a server sending gigabytes, a line without end). It also notes why a
read failed (`failure`): a socket timeout or a cut from the event loop is
`mail.timeout`, whatever the library makes of the error it then sees.

The libraries get this object as their socket: they read through `makefile("rb")`
(a buffered reader over the count) and write through `sendall`. TLS is set up beneath
it (`secure`), so the count is of the protocol's bytes, and the buffered reader made
before STARTTLS is dropped with whatever it held (nothing a server sent before TLS is
read after it)."""

import io
import socket
import ssl
import threading
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from typing import Any

from app.modules.mail.provider import PROTOCOL, TIMEOUT, MailFailed

OVERHEAD = 64 * 1024  # greeting, capabilities and response lines around a call's data


class CountingSocket:
    def __init__(self, sock: socket.socket, max_bytes: int) -> None:
        self.inner: socket.socket = sock
        self.limit = max_bytes
        self.received = 0
        self.consumed = 0  # what the current reader handed on (`makefile`)
        self.failure: str | None = None
        self._over = PROTOCOL
        self._cut = threading.Event()

    def left(self) -> int:
        return max(self.limit - self.received, 0)

    def unread(self) -> int:
        """What the bound still allows the reader to hand on: the bytes left to
        receive and those already received into the reader's buffer (review R9b-1:
        a literal's first bytes come in with its line)."""
        return max(self.limit - self.consumed, 0)

    @contextmanager
    def phase(self, max_bytes: int, code: str = PROTOCOL) -> Iterator[None]:
        """One step of a call (Task 9b: a SEARCH answer, a page of heads): within it at
        most `max_bytes` more are read, beyond them the call ends with `code`; after
        it, the bytes that were left before it are left again (the call's own reserve
        for its goodbye)."""
        left, over = self.left(), self._over
        self.limit, self._over = self.received + max_bytes, code
        try:
            yield
        finally:
            self.limit, self._over = self.received + left, over

    def _fail(self, code: str) -> MailFailed:
        if self.failure is None:
            self.failure = code
        return MailFailed(self.failure)

    def recv_into(self, buffer: memoryview | bytearray, nbytes: int = 0) -> int:
        """Reads at most one byte past the bound, so a server sending more is caught
        before more is taken."""
        if self.failure is not None:
            raise MailFailed(self.failure)
        view = memoryview(buffer)
        wanted = nbytes or len(view)
        room = min(wanted, self.limit - self.received + 1)
        try:
            count = self.inner.recv_into(view[:room], room)
        except TimeoutError:
            raise self._fail(TIMEOUT) from None
        except OSError:
            if self._cut.is_set():
                raise self._fail(TIMEOUT) from None
            raise
        if count == 0 and self._cut.is_set():
            raise self._fail(TIMEOUT)
        self.received += count
        if self.received > self.limit:
            raise self._fail(self._over)
        return count

    def recv(self, size: int) -> bytes:
        buffer = bytearray(size)
        count = self.recv_into(buffer, size)
        return bytes(buffer[:count])

    def sendall(self, data: bytes) -> None:
        if self.failure is not None:
            raise MailFailed(self.failure)
        try:
            self.inner.sendall(data)
        except TimeoutError:
            raise self._fail(TIMEOUT) from None
        except OSError:
            if self._cut.is_set():
                raise self._fail(TIMEOUT) from None
            raise

    def makefile(self, mode: str = "rb") -> io.BufferedReader:
        if mode != "rb":
            raise ValueError("the counting socket is read as bytes only")
        self.consumed = self.received  # a new reader holds nothing yet
        return _Reader(self)

    def secure(self, wrap: Callable[[socket.socket], ssl.SSLSocket]) -> None:
        """TLS beneath the count (implicit TLS or STARTTLS). `wrap` gives the socket
        before its handshake (`egress_tcp.tls`): it is ours before the handshake begins,
        so a cut reaches the handshake (review R9a-2)."""
        try:
            wrapped = wrap(self.inner)
            self.inner = wrapped
            if self._cut.is_set():  # cut while the plain socket was being detached
                raise self._fail(TIMEOUT)
            wrapped.do_handshake()
        except TimeoutError:
            raise self._fail(TIMEOUT) from None
        except OSError:  # `ssl.SSLError` too
            if self._cut.is_set():
                raise self._fail(TIMEOUT) from None
            raise

    def cut(self) -> None:
        """From the event loop: end every blocked read and write now. A plain
        `close()` does not reliably wake a blocked `recv` under Linux; `shutdown` on
        the descriptor does (called on the base class, so an `SSLSocket` keeps its
        state for the thread that is still inside it)."""
        self._cut.set()
        try:
            socket.socket.shutdown(self.inner, socket.SHUT_RDWR)
        except OSError:
            pass

    def settimeout(self, seconds: float | None) -> None:
        self.inner.settimeout(seconds)

    def fileno(self) -> int:
        return self.inner.fileno()

    def shutdown(self, how: int) -> None:
        self.inner.shutdown(how)

    def close(self) -> None:
        self.inner.close()


class _Reader(io.BufferedReader):
    """The buffered reader the libraries get: it notes what it hands on (the ways
    `imaplib`, `smtplib` and the spool read)."""

    def __init__(self, counting: CountingSocket) -> None:
        super().__init__(_Counted(counting))
        self._counting = counting

    def _handed(self, data: bytes) -> bytes:
        self._counting.consumed += len(data)
        return data

    def read(self, size: int | None = -1) -> bytes:
        return self._handed(super().read(size))

    def read1(self, size: int = -1) -> bytes:
        return self._handed(super().read1(size))

    def readline(self, size: int | None = -1) -> bytes:
        return self._handed(super().readline(size))

    def readinto(self, buffer: Any) -> int:
        count = super().readinto(buffer)
        self._counting.consumed += count
        return count

    def readinto1(self, buffer: Any) -> int:
        count = super().readinto1(buffer)
        self._counting.consumed += count
        return count


class _Counted(io.RawIOBase):
    def __init__(self, counting: CountingSocket) -> None:
        self._counting = counting

    def readable(self) -> bool:
        return True

    def readinto(self, buffer: memoryview | bytearray) -> int:  # type: ignore[override]
        return self._counting.recv_into(buffer)
