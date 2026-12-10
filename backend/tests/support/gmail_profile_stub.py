"""A local https server standing in for Gmail's `users.getProfile` in tests (plan M11
task 11: which address a Gmail consent reached; never the real network), for
`gmail.test` under `/gmail/v1` (fixtures in `tests/factories_mailboxes_gmail.py`).

Every request is logged (path and bearer token); a scripted status (`fail`) answers
before anything else, a token in `refused` is 401, else the profile names `address`
(or the token's own in `by_token`). Task 10's Gmail stub may take this one in."""

import socket
import tempfile
import threading
from dataclasses import dataclass, field
from pathlib import Path

import uvicorn
from starlette.applications import Starlette
from starlette.requests import Request
from starlette.responses import JSONResponse, Response
from starlette.routing import Route

from tests.support.openai_stub import self_signed

BASE = "/gmail/v1"
NAMES = ["gmail.test"]
ADDRESS = "team.mail@example.com"


@dataclass
class GmailProfileState:
    address: str = ADDRESS
    by_token: dict[str, str] = field(default_factory=dict)
    refused: set[str] = field(default_factory=set)
    fail: int | None = None
    log: list[tuple[str, str]] = field(default_factory=list)  # (path, token)

    def reset(self) -> None:
        self.address = ADDRESS
        self.by_token.clear()
        self.refused.clear()
        self.fail = None
        self.log.clear()


def build_app(state: GmailProfileState) -> Starlette:
    async def profile(request: Request) -> Response:
        token = request.headers.get("authorization", "").removeprefix("Bearer ")
        state.log.append((request.url.path, token))
        if state.fail is not None:
            return JSONResponse({"error": {"code": state.fail}}, status_code=state.fail)
        if token in state.refused or not token:
            return JSONResponse({"error": {"code": 401}}, status_code=401)
        address = state.by_token.get(token, state.address)
        return JSONResponse({"emailAddress": address, "messagesTotal": 3, "historyId": "7"})

    return Starlette(routes=[Route(f"{BASE}/users/me/profile", profile)])


class GmailProfileStub:
    """The stub on 127.0.0.1 in a thread of its own, serving https for `NAMES`."""

    def __init__(self) -> None:
        self.state = GmailProfileState()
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

    @property
    def origin(self) -> str:
        return f"https://gmail.test:{self.port}"

    @property
    def base(self) -> str:
        return f"{self.origin}{BASE}"

    def start(self) -> "GmailProfileStub":
        self._thread.start()
        for _ in range(500):
            if self._server.started:
                return self
            threading.Event().wait(0.01)
        raise RuntimeError("stub did not start")

    def stop(self) -> None:
        self._server.should_exit = True
        self._thread.join(timeout=5)
        self._socket.close()
        self._dir.cleanup()
