"""The common part of the IMAP and SMTP stubs (plan M11 Task 9a): a line server on
127.0.0.1 and an ephemeral port, one thread per connection, TLS from the first byte
(`security="tls"`) or after STARTTLS (`"starttls"`) with a certificate for the stub's
names that is its own CA (`openai_stub.self_signed`; a test trusts it through
`egress.Network`). Every line the stub reads is logged (`StubState.log`), so a test
asserts what went over the wire; every connection's end is counted (`StubState.ended`).

Hostile modes (`StubState.modes`), shared: `silent` (accepts, says nothing),
`endless_line` (one greeting line that never ends), `flood` (a greeting, then lines
without end). The protocols add their own (`imap_stub`, `smtp_stub`).

`MARKER` is server text a test looks for in every error the app raises: it must find
it nowhere (I9)."""

import contextlib
import socket
import ssl
import tempfile
import threading
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

from tests.support.openai_stub import self_signed

MARKER = "SERVER-SAYS-7f3a"
CHUNK = b"* OK " + b"x" * 60 + b"\r\n"


@dataclass
class StubState:
    modes: set[str] = field(default_factory=set)
    users: dict[str, str] = field(default_factory=dict)
    log: list[bytes] = field(default_factory=list)
    connections: int = 0
    sent: int = 0  # bytes the stub sent (Task 9b: what a call read at most)
    ended: int = 0
    ended_event: threading.Event = field(default_factory=threading.Event)
    lock: threading.Lock = field(default_factory=threading.Lock)

    def reset(self) -> None:
        with self.lock:
            self.modes.clear()
            self.users.clear()
            self.log.clear()
            self.connections = 0
            self.sent = 0
            self.ended = 0
            self.ended_event = threading.Event()

    def lines(self) -> list[bytes]:
        with self.lock:
            return list(self.log)

    def wire(self) -> bytes:
        """Everything the stub read, as one byte string to search."""
        return b"\n".join(self.lines())


class Wire:
    """One connection, seen from the stub."""

    def __init__(self, sock: socket.socket, stub: "LineStub") -> None:
        self.sock: socket.socket = sock
        self.stub = stub
        self.file = sock.makefile("rb")

    def send(self, data: bytes) -> None:
        with self.stub.state.lock:
            self.stub.state.sent += len(data)
        self.sock.sendall(data)

    def read_exact(self, size: int) -> bytes | None:
        """A literal of `size` bytes, logged as `LITERAL <bytes>`; None at the end."""
        try:
            data = self.file.read(size)
        except OSError:
            return None
        if len(data) != size:
            return None
        with self.stub.state.lock:
            self.stub.state.log.append(b"LITERAL " + data)
        return data

    def line(self) -> bytes | None:
        """The next line, logged without its line break; None at the end."""
        try:
            raw = self.file.readline(1_000_000)
        except OSError:
            return None
        if not raw:
            return None
        text = raw.rstrip(b"\r\n")
        with self.stub.state.lock:
            self.stub.state.log.append(text)
        return text

    def upgrade(self) -> None:
        self.sock = self.stub.server_context.wrap_socket(self.sock, server_side=True)
        self.file = self.sock.makefile("rb")

    def flood(self) -> None:
        with contextlib.suppress(OSError):
            while not self.stub.stopping.is_set():
                self.sock.sendall(CHUNK * 1024)

    def endless_line(self, start: bytes) -> None:
        with contextlib.suppress(OSError):
            self.sock.sendall(start)
            while not self.stub.stopping.is_set():
                self.sock.sendall(b"x" * 65536)

    def hold(self) -> None:
        """Say nothing; read until the client goes (or the stub stops)."""
        while not self.stub.stopping.is_set():
            try:
                if not self.sock.recv(4096):
                    return
            except TimeoutError:
                continue
            except OSError:
                return


class LineStub:
    names: tuple[str, ...] = ()

    def __init__(self, security: str) -> None:
        self.security = security
        self.state = StubState()
        self.stopping = threading.Event()
        self._dir = tempfile.TemporaryDirectory()
        self.cert_path, key_path = self_signed(Path(self._dir.name), list(self.names))
        self.server_context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        self.server_context.load_cert_chain(self.cert_path, key_path)
        self._listener = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self._listener.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self._listener.bind(("127.0.0.1", 0))
        self._listener.listen(32)
        self._listener.settimeout(0.2)
        self.port: int = self._listener.getsockname()[1]
        self._thread = threading.Thread(target=self._accept, daemon=True)

    def start(self) -> "LineStub":
        self._thread.start()
        return self

    def stop(self) -> None:
        self.stopping.set()
        self._thread.join(timeout=5)
        self._listener.close()
        self._dir.cleanup()

    def session(self, wire: Wire) -> None:  # pragma: no cover - each protocol's own
        raise NotImplementedError

    def _accept(self) -> None:
        while not self.stopping.is_set():
            try:
                sock, _ = self._listener.accept()
            except TimeoutError:
                continue
            except OSError:
                return
            with self.state.lock:
                self.state.connections += 1
            threading.Thread(target=self._serve, args=(sock,), daemon=True).start()

    def _serve(self, sock: socket.socket) -> None:
        state = self.state
        sock.settimeout(0.5)
        try:
            if self.security == "tls":
                sock = self.server_context.wrap_socket(sock, server_side=True)
            wire = Wire(sock, self)
            if "silent" in state.modes:
                wire.hold()
            else:
                self._run(wire)
        except (OSError, ssl.SSLError):
            pass
        finally:
            with contextlib.suppress(OSError):
                sock.close()
            with state.lock:
                state.ended += 1
                state.ended_event.set()

    def _run(self, wire: Wire) -> None:
        wire.sock.settimeout(10)
        self.session(wire)


def until(predicate: Callable[[], bool], event: threading.Event, seconds: float = 5.0) -> bool:
    """Wait for `predicate`, woken by `event` (a bounded wait, never a measurement)."""
    for _ in range(int(seconds * 10)):
        if predicate():
            return True
        event.wait(0.1)
    return predicate()
