"""A local https server standing in for the Google Drive API v3 in tests (plan M11 task
2: never the real network), for `drive.test` (and `elsewhere.test`, a host that is not
Google's) under `/drive/v3` (fixtures `drive_stub`, `drive_egress`:
`tests/factories_drive.py`).

Every request is logged first (method, host, path, query, headers), then checked: a
scripted answer (`fail`, also a redirect) comes before anything else, then the bearer
token (`tokens`, `refused`), then, while `all_drives` is on (the default), a request
without `supportsAllDrives=true` (and a list without `includeItemsFromAllDrives=true`)
is refused with 400 (`files.export`, which takes `mimeType` alone, refuses any other
parameter), and a query (`q`) over `max_query` characters too; then the route:
`files.list` (`q` read by `google_drive_query.py`, pages of `pageSize`),
`files.get` (404 for an unknown id, 403 `forbidden` for one in `forbidden`),
`alt=media` and `files.export`. Answers can be made large (`huge`, bytes of padding),
packed (`packed`, gzip) and slow (`drip`, seconds between chunks of `chunk` bytes)."""

import asyncio
import gzip
import json
import socket
import tempfile
import threading
from collections import deque
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import uvicorn
from starlette.applications import Starlette
from starlette.requests import Request
from starlette.responses import Response, StreamingResponse
from starlette.routing import Route

from tests.support.google_drive_query import Item, parse
from tests.support.openai_stub import self_signed

NAMES = ["drive.test", "elsewhere.test"]
BASE = "/drive/v3"
FOLDER = "application/vnd.google-apps.folder"


@dataclass
class StubFile:
    id: str
    name: str
    mime: str = "text/plain"
    parents: list[str] = field(default_factory=list)
    content: bytes = b""
    exports: dict[str, bytes] = field(default_factory=dict)
    modified: str = "2026-12-01T09:30:00.000Z"
    shared_drive: bool = False
    trashed: bool = False

    def resource(self) -> dict[str, Any]:
        body: dict[str, Any] = {
            "id": self.id,
            "name": self.name,
            "mimeType": self.mime,
            "modifiedTime": self.modified,
            "parents": list(self.parents),
        }
        if not self.mime.startswith("application/vnd.google-apps."):
            body["size"] = str(len(self.content))
        if self.shared_drive:
            body["driveId"] = "0AShared"
        return body


@dataclass(frozen=True)
class Logged:
    method: str
    host: str
    path: str
    query: dict[str, str]
    headers: dict[str, str]


@dataclass(frozen=True)
class Scripted:
    status: int
    reason: str | None = None
    retry_after: str | None = None
    location: str | None = None


@dataclass
class DriveStubState:
    files: dict[str, StubFile] = field(default_factory=dict)
    tokens: set[str] | None = None
    refused: set[str] = field(default_factory=set)
    forbidden: set[str] = field(default_factory=set)
    all_drives: bool = True
    max_query: int = 4000
    huge: int = 0
    packed: bool = False
    drip: float = 0.0
    chunk: int = 1024
    scripted: deque[Scripted] = field(default_factory=deque)
    searched: list[str] = field(default_factory=list)
    log: list[Logged] = field(default_factory=list)
    lock: threading.Lock = field(default_factory=threading.Lock)

    def reset(self) -> None:
        fresh = DriveStubState()
        for name in fresh.__dataclass_fields__:
            if name != "lock":
                setattr(self, name, getattr(fresh, name))

    def add(self, file_id: str, name: str, **kwargs: Any) -> StubFile:
        made = StubFile(file_id, name, **kwargs)
        self.files[file_id] = made
        return made

    def fail(self, status: int, reason: str | None = None, **kwargs: Any) -> None:
        self.scripted.append(Scripted(status, reason, **kwargs))

    def requests(self) -> list[Logged]:
        return [r for r in self.log if r.path.startswith(BASE)]


def error(status: int, reason: str) -> tuple[int, dict[str, Any]]:
    return status, {"error": {"code": status, "errors": [{"reason": reason}]}}


def _flag(query: dict[str, str], name: str) -> bool:
    return query.get(name) == "true"


def _listing(state: DriveStubState, query: dict[str, str]) -> tuple[int, dict[str, Any]]:
    if state.all_drives and not _flag(query, "includeItemsFromAllDrives"):
        return error(400, "badRequest")
    q = query.get("q", "")
    if len(q) > state.max_query:
        return error(400, "invalid")
    try:
        test = parse(q, state.searched) if q else (lambda item: True)
    except ValueError:
        return error(400, "invalid")
    every_drive = _flag(query, "includeItemsFromAllDrives") and _flag(query, "supportsAllDrives")
    found = [
        f
        for f in sorted(state.files.values(), key=lambda f: f.id)
        if (every_drive or not f.shared_drive)
        and test(
            Item(f.name, f.content.decode(errors="replace"), tuple(f.parents), f.trashed, f.mime)
        )
    ]
    size = int(query.get("pageSize", "100"))
    start = int(query.get("pageToken", "p0").removeprefix("p"))
    body: dict[str, Any] = {"files": [f.resource() for f in found[start : start + size]]}
    if start + size < len(found):
        body["nextPageToken"] = f"p{start + size}"
    return 200, body


def _one(
    state: DriveStubState, file_id: str, query: dict[str, str], export: bool
) -> tuple[int, dict[str, Any] | bytes]:
    found = state.files.get(file_id)
    hidden = found is not None and found.shared_drive and not export
    if found is None or (hidden and not _flag(query, "supportsAllDrives")):
        return error(404, "notFound")
    if file_id in state.forbidden:
        return error(403, "forbidden")
    if export:
        content = found.exports.get(query.get("mimeType", ""))
        return (200, content) if content is not None else error(400, "badRequest")
    if query.get("alt") == "media":
        if found.mime.startswith("application/vnd.google-apps."):
            return error(403, "fileNotDownloadable")
        return 200, found.content
    return 200, found.resource()


def _route(state: DriveStubState, request: Request) -> tuple[int, dict[str, Any] | bytes]:
    query = dict(request.query_params)
    export = request.url.path.endswith("/export")
    if export and set(query) != {"mimeType"}:
        return error(400, "invalidParameter")  # `files.export` takes `mimeType` alone
    if not export and state.all_drives and not _flag(query, "supportsAllDrives"):
        return error(400, "badRequest")
    file_id = request.path_params.get("file_id")
    if file_id is None:
        return _listing(state, query)
    return _one(state, file_id, query, export)


def _respond(state: DriveStubState, status: int, body: dict[str, Any] | bytes) -> Response:
    raw = body if isinstance(body, bytes) else json.dumps(body).encode()
    kind = "application/octet-stream" if isinstance(body, bytes) else "application/json"
    if state.huge:
        raw = raw + b" " * state.huge
    headers = {"content-type": kind}
    if state.packed:
        raw = gzip.compress(raw)
        headers["content-encoding"] = "gzip"
    if not state.drip:
        return Response(raw, status_code=status, headers=headers)
    pause, size = state.drip, state.chunk

    async def dripping() -> Any:
        for at in range(0, len(raw), size):
            yield raw[at : at + size]
            await asyncio.sleep(pause)

    return StreamingResponse(dripping(), status_code=status, headers=headers)


def build_app(state: DriveStubState) -> Starlette:
    async def handle(request: Request) -> Response:
        headers = {k.lower(): v for k, v in request.headers.items()}
        with state.lock:
            state.log.append(
                Logged(
                    request.method,
                    headers.get("host", "").split(":")[0],
                    request.url.path,
                    dict(request.query_params),
                    headers,
                )
            )
            if state.scripted:
                s = state.scripted.popleft()
                if s.location is not None:
                    return Response(status_code=s.status, headers={"location": s.location})
                extra = {"retry-after": s.retry_after} if s.retry_after else {}
                status, body = error(s.status, s.reason or "backendError")
                return Response(json.dumps(body), status_code=status, headers=extra)
            token = headers.get("authorization", "").removeprefix("Bearer ")
            if token in state.refused or (state.tokens is not None and token not in state.tokens):
                status, body = error(401, "authError")
                return Response(json.dumps(body), status_code=status)
            status, answer = _route(state, request)
            return _respond(state, status, answer)

    paths = [f"{BASE}/files", f"{BASE}/files/{{file_id}}", f"{BASE}/files/{{file_id}}/export"]
    return Starlette(routes=[Route(p, handle, methods=["GET"]) for p in paths])


class DriveStub:
    """The stub on 127.0.0.1 in a thread of its own, serving https for `NAMES`."""

    def __init__(self) -> None:
        self.state = DriveStubState()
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
        return f"https://drive.test:{self.port}"

    @property
    def base(self) -> str:
        return f"{self.origin}{BASE}"

    @property
    def elsewhere(self) -> str:
        return f"https://elsewhere.test:{self.port}{BASE}"

    def start(self) -> "DriveStub":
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
