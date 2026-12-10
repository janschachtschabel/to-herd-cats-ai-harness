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
`files.list` (`q` read by `google_drive_query.py`, pages of `pageSize`, never a file
`only` other tokens open; `corpora`
`user` (the default) holds no shared drive's file, `allDrives` all, `drive` needs a
`driveId`, any other 400; with `allDrives` the answer says `incompleteSearch` as
`incomplete` sets it; a folder named by `in parents` that is unknown, forbidden or
`unreadable` (or `only` other tokens open) is 404 "File not found" while `strict_parents` is on, the default, as
real Drive answers it, to be confirmed at J1, review R2-3), `files.get` (404 for an
unknown id and for one `only` other tokens open, 403 `forbidden` for one in
`forbidden`, 500 for one in `unreadable`),
`alt=media` and `files.export` (403 `fileNotExportable` for a file that is no Google
document, 403 `exportSizeLimitExceeded` for one in `export_too_large`, 400 for a type
it lacks). Answers can be made large (`huge`, bytes of padding),
packed (`packed`, gzip) and slow (`drip`, seconds between chunks of `chunk` bytes)."""

import asyncio
import gzip
import json
import socket
import tempfile
import threading
from pathlib import Path
from typing import Any

import uvicorn
from starlette.applications import Starlette
from starlette.requests import Request
from starlette.responses import Response, StreamingResponse
from starlette.routing import Route

from tests.support.google_drive_query import Item, parse
from tests.support.google_drive_state import (
    BASE,
    CORPORA,
    FOLDER,
    NAMES,
    DriveStubState,
    Logged,
    Scripted,
    StubFile,
)
from tests.support.openai_stub import self_signed

__all__ = [
    "BASE",
    "FOLDER",
    "NAMES",
    "DriveStub",
    "DriveStubState",
    "Logged",
    "Scripted",
    "StubFile",
    "build_app",
]


def error(status: int, reason: str) -> tuple[int, dict[str, Any]]:
    return status, {"error": {"code": status, "errors": [{"reason": reason}]}}


def _flag(query: dict[str, str], name: str) -> bool:
    return query.get(name) == "true"


def _opens(state: DriveStubState, file_id: str, token: str) -> bool:
    return file_id not in state.only or token in state.only[file_id]


def _readable(state: DriveStubState, file_id: str, token: str) -> bool:
    known = file_id in state.files and _opens(state, file_id, token)
    return known and file_id not in state.forbidden and file_id not in state.unreadable


def _listing(
    state: DriveStubState, query: dict[str, str], token: str = ""
) -> tuple[int, dict[str, Any]]:
    if state.all_drives and not _flag(query, "includeItemsFromAllDrives"):
        return error(400, "badRequest")
    q = query.get("q", "")
    if len(q) > state.max_query:
        return error(400, "invalid")
    corpora = query.get("corpora", "user")
    if corpora not in CORPORA or (corpora == "drive" and "driveId" not in query):
        return error(400, "invalid")
    named: list[str] = []
    try:
        test = parse(q, state.searched, named) if q else (lambda item: True)
    except ValueError:
        return error(400, "invalid")
    if state.strict_parents and any(not _readable(state, p, token) for p in named):
        return error(404, "notFound")
    every_drive = (
        _flag(query, "includeItemsFromAllDrives")
        and _flag(query, "supportsAllDrives")
        and corpora in ("allDrives", "drive")
    )
    found = [
        f
        for f in sorted(state.files.values(), key=lambda f: f.id)
        if (every_drive or not f.shared_drive)
        and _opens(state, f.id, token)
        and test(
            Item(f.name, f.content.decode(errors="replace"), tuple(f.parents), f.trashed, f.mime)
        )
    ]
    size = int(query.get("pageSize", "100"))
    start = int(query.get("pageToken", "p0").removeprefix("p"))
    body: dict[str, Any] = {
        "files": [f.resource() for f in found[start : start + size]],
        "incompleteSearch": state.incomplete and corpora == "allDrives",
    }
    if start + size < len(found):
        body["nextPageToken"] = f"p{start + size}"
    return 200, body


def _one(
    state: DriveStubState, file_id: str, query: dict[str, str], export: bool, token: str
) -> tuple[int, dict[str, Any] | bytes]:
    if file_id in state.unreadable:
        return error(500, "backendError")
    found = state.files.get(file_id)
    if file_id in state.only and token not in state.only[file_id]:
        found = None
    hidden = found is not None and found.shared_drive and not export
    if found is None or (hidden and not _flag(query, "supportsAllDrives")):
        return error(404, "notFound")
    if file_id in state.forbidden:
        return error(403, "forbidden")
    if export:
        if not found.mime.startswith("application/vnd.google-apps."):
            return error(403, "fileNotExportable")
        if file_id in state.export_too_large:
            return error(403, "exportSizeLimitExceeded")
        content = found.exports.get(query.get("mimeType", ""))
        return (200, content) if content is not None else error(400, "badRequest")
    if query.get("alt") == "media":
        if found.mime.startswith("application/vnd.google-apps."):
            return error(403, "fileNotDownloadable")
        return 200, found.content
    return 200, found.resource()


def _route(state: DriveStubState, request: Request) -> tuple[int, dict[str, Any] | bytes]:
    query = dict(request.query_params)
    token = request.headers.get("authorization", "").removeprefix("Bearer ")
    if request.url.path == f"{BASE}/about":
        if query != {"fields": "user(permissionId)"}:
            return error(400, "invalidParameter")
        return 200, {"user": {"permissionId": state.subjects.get(token, state.subject)}}
    export = request.url.path.endswith("/export")
    if export and set(query) != {"mimeType"}:
        return error(400, "invalidParameter")  # `files.export` takes `mimeType` alone
    if not export and state.all_drives and not _flag(query, "supportsAllDrives"):
        return error(400, "badRequest")
    file_id = request.path_params.get("file_id")
    if file_id is None:
        return _listing(state, query, token)
    return _one(state, file_id, query, export, token)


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

    paths = [
        f"{BASE}/about",
        f"{BASE}/files",
        f"{BASE}/files/{{file_id}}",
        f"{BASE}/files/{{file_id}}/export",
    ]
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
