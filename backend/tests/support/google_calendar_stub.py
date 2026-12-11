"""A local https server standing in for the Google Calendar API v3 in tests (plan M10
task 14: never the real network). What it holds and answers: `google_calendar_state.py`;
this module serves it for `google.test` under `/calendar/v3` (the fixtures
`google_stub` and `google_egress`, `tests/factories_google.py`).

Every request is logged first (method, path, query, headers, JSON body), then checked:
a scripted failure (`fail`) answers before anything else, then the bearer token
(`tokens`), then the route.
"""

import json
import socket
import tempfile
import threading
from pathlib import Path
from typing import Any

import uvicorn
from starlette.applications import Starlette
from starlette.requests import Request
from starlette.responses import JSONResponse, Response
from starlette.routing import Route

from tests.support.google_calendar_state import Answer, GoogleStubState, Logged, error
from tests.support.openai_stub import self_signed

NAMES = ["google.test"]
BASE = "/calendar/v3"


def _respond(answer: Answer) -> Response:
    if answer.body is None:
        return Response(status_code=answer.status, headers=answer.headers)
    return JSONResponse(answer.body, status_code=answer.status, headers=answer.headers)


def build_app(state: GoogleStubState) -> Starlette:
    async def handle(request: Request) -> Response:
        raw = await request.body()
        try:
            body: Any = json.loads(raw) if raw else None
        except ValueError:
            body = None
        headers = {k.lower(): v for k, v in request.headers.items()}
        query = dict(request.query_params)
        params = request.path_params
        with state.lock:
            state.log.append(Logged(request.method, request.url.path, query, headers, body))
            answer = state.scripted(request.method)
            if answer is None:
                token = headers.get("authorization", "").removeprefix("Bearer ")
                if token in state.refused or (
                    state.tokens is not None and token not in state.tokens
                ):
                    answer = error(401, "authError")
            if answer is None:
                answer = _route(state, request.method, params, query, body, headers)
        return _respond(answer)

    paths = [
        f"{BASE}/users/me/calendarList",
        f"{BASE}/users/me/calendarList/{{list_id}}",
        f"{BASE}/calendars/{{cal}}/events",
        f"{BASE}/calendars/{{cal}}/events/{{event}}",
    ]
    methods = ["GET", "POST", "PATCH", "DELETE", "PUT"]
    return Starlette(routes=[Route(p, handle, methods=methods) for p in paths])


def _route(
    state: GoogleStubState,
    method: str,
    params: dict[str, str],
    query: dict[str, str],
    body: Any,
    headers: dict[str, str],
) -> Answer:
    if "list_id" in params:
        return state.primary() if params["list_id"] == "primary" else error(404, "notFound")
    if "cal" not in params:
        return state.calendar_list(query) if method == "GET" else error(405, "badMethod")
    cal = params["cal"]
    if cal not in state.calendars:
        return error(404, "notFound")
    event = params.get("event")
    if event is None:
        if method == "GET":
            return state.events(cal, query)
        if method == "POST" and isinstance(body, dict):
            return state.insert(cal, body)
        return error(400, "badRequest")
    if method == "GET":
        return state.get(cal, event)
    if method == "PATCH" and isinstance(body, dict):
        return state.patch(cal, event, body, headers.get("if-match"))
    if method == "DELETE":
        return state.delete(cal, event, headers.get("if-match"))
    return error(400, "badRequest")


class GoogleStub:
    """The stub on 127.0.0.1 in a thread of its own, serving https for `google.test`."""

    def __init__(self) -> None:
        self.state = GoogleStubState()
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
        return f"https://google.test:{self.port}"

    @property
    def base(self) -> str:
        return f"{self.origin}{BASE}"

    def start(self) -> "GoogleStub":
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
