"""A local https server for calendar subscriptions in tests (plan M10 task 8b: never the
real network). It serves whatever a test scripts per path (`IcsStubState.answers`):
a status, headers, a body (packed with gzip or deflate on request), or a hang (no
answer until the test ends). Every request is logged with its path and headers, so a
test asserts what went over the wire (`If-None-Match`, `Accept-Encoding`).

TLS for `ics.test`, `other.test` and `private.test` in one certificate; the fixture
`ics_egress` (`tests/factories_subscriptions.py`) resolves the names (`private.test`
to a private address no stub listens on) and trusts the certificate.
"""

import asyncio
import gzip
import socket
import tempfile
import threading
import zlib
from dataclasses import dataclass, field
from pathlib import Path

import uvicorn
from starlette.applications import Starlette
from starlette.requests import Request
from starlette.responses import Response
from starlette.routing import Route

from tests.support.openai_stub import self_signed

NAMES = ["ics.test", "other.test", "private.test"]


@dataclass
class Answer:
    status: int = 200
    body: bytes = b""
    headers: dict[str, str] = field(default_factory=dict)
    packed: str | None = None  # "gzip" or "deflate": the body is sent packed so
    hang: bool = False  # never answers (until the stub is reset)


@dataclass
class IcsStubState:
    answers: dict[str, Answer] = field(default_factory=dict)
    log: list[tuple[str, dict[str, str]]] = field(default_factory=list)
    released: threading.Event = field(default_factory=threading.Event)
    lock: threading.Lock = field(default_factory=threading.Lock)

    def reset(self) -> None:
        self.released.set()  # a hanging request ends
        with self.lock:
            self.answers.clear()
            self.log.clear()
        self.released = threading.Event()

    def serve(self, path: str, answer: Answer) -> None:
        with self.lock:
            self.answers[path] = answer

    def requests(self, path: str) -> list[dict[str, str]]:
        with self.lock:
            return [headers for logged, headers in self.log if logged == path]


def _packed(answer: Answer) -> tuple[bytes, dict[str, str]]:
    headers = dict(answer.headers)
    if answer.packed == "gzip":
        return gzip.compress(answer.body), {**headers, "content-encoding": "gzip"}
    if answer.packed == "deflate":
        return zlib.compress(answer.body), {**headers, "content-encoding": "deflate"}
    return answer.body, headers


def build_app(state: IcsStubState) -> Starlette:
    async def any_path(request: Request) -> Response:
        path = request.url.path
        with state.lock:
            state.log.append((path, {k.lower(): v for k, v in request.headers.items()}))
            answer = state.answers.get(path)
            released = state.released
        if answer is None:
            return Response(b"no such page here: secret-internal-text", status_code=404)
        if answer.hang:
            await asyncio.to_thread(released.wait, 300)  # until the test ends
            return Response(b"", status_code=503)
        body, headers = _packed(answer)
        return Response(body, status_code=answer.status, headers=headers)

    return Starlette(routes=[Route("/{path:path}", any_path, methods=["GET"])])


class IcsStub:
    """The stub on 127.0.0.1 in a thread of its own, serving https for `NAMES`."""

    def __init__(self) -> None:
        self.state = IcsStubState()
        self._dir = tempfile.TemporaryDirectory()
        self.cert_path, key_path = self_signed(Path(self._dir.name), NAMES)
        self._socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self._socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self._socket.bind(("127.0.0.1", 0))
        self.port: int = self._socket.getsockname()[1]
        config = uvicorn.Config(
            build_app(self.state),
            log_config=None,
            log_level=None,
            access_log=False,
            ssl_certfile=str(self.cert_path),
            ssl_keyfile=str(key_path),
            timeout_graceful_shutdown=1,
        )
        self._server = uvicorn.Server(config)
        self._thread = threading.Thread(
            target=self._server.run, kwargs={"sockets": [self._socket]}, daemon=True
        )

    def url(self, path: str, host: str = "ics.test", scheme: str = "https") -> str:
        return f"{scheme}://{host}:{self.port}{path}"

    def start(self) -> "IcsStub":
        self._thread.start()
        for _ in range(500):
            if self._server.started:
                return self
            threading.Event().wait(0.01)
        raise RuntimeError("stub did not start")

    def stop(self) -> None:
        self.state.released.set()
        self._server.should_exit = True
        self._thread.join(timeout=5)
        self._socket.close()
        self._dir.cleanup()
