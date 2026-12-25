"""A local https server standing in for the writing half of the Google Drive API v3
(folders, resumable uploads, listing by `appProperties`, ranged downloads, deleting),
for `drive.test` (fixtures `copies_stub`, `copies_google`: `tests/factories_backup_drive`).
Reading as a person's Drive does stays `google_drive_stub.py`'s.

As Google documents it: `POST …/upload/drive/v3/files?uploadType=resumable` answers 200
with the session's address in `Location`; a `PUT` there takes pieces whose length is a
multiple of 256 KiB except the last (else 400) and answers 308 with `Range: bytes=0-N`,
the last one 200 with the file; `Content-Range: bytes */SIZE` asks how much arrived; a
session it no longer knows is 404. `drive.file`: every file here was made by the app.

`script` holds answers given once before anything else, by kind of request (`begin`,
`put`, `keep`, `list`, `get`, `media`, `delete`, `folder`): a status with a reason, or for `put`
`"lost"`: the piece is taken, the answer is a 503. `refused` tokens are 401.

As a process of its own (`python -m tests.support.google_upload_stub`, the browser tests)
it is served over https for one name; `GET /_stub/log` tells the copies it holds (name,
size, the first eight bytes) without a token, `POST /_stub/reset` empties it."""

import argparse
import hashlib
import json
import re
from collections import defaultdict
from dataclasses import dataclass, field
from typing import Any
from uuid import uuid4

import uvicorn
from starlette.applications import Starlette
from starlette.requests import Request
from starlette.responses import JSONResponse, Response
from starlette.routing import Route

from tests.support.https_stub import HttpsStub

FOLDER = "application/vnd.google-apps.folder"
UNIT = 256 * 1024
_MARK = re.compile(r"appProperties has \{ key='(\w+)' and value='(\w+)' \}")
_PARENT = re.compile(r"'([\w-]+)' in parents")


@dataclass
class Stored:
    id: str
    name: str
    mime: str
    marks: dict[str, str]
    parents: list[str]
    content: bytes = field(default=b"", repr=False)
    trashed: bool = False
    digest: str | None = None  # set: told instead of the true one

    def resource(self) -> dict[str, Any]:
        out: dict[str, Any] = {
            "id": self.id,
            "name": self.name,
            "mimeType": self.mime,
            "trashed": self.trashed,
            "appProperties": self.marks,
        }
        if self.mime != FOLDER:
            out["size"] = str(len(self.content))
            out["sha256Checksum"] = self.digest or hashlib.sha256(self.content).hexdigest()
        return out


@dataclass
class Upload:
    meta: dict[str, Any]
    size: int
    content: bytearray = field(default_factory=bytearray, repr=False)


@dataclass
class UploadState:
    files: dict[str, Stored] = field(default_factory=dict)
    uploads: dict[str, Upload] = field(default_factory=dict)
    script: dict[str, list[tuple[int, str]]] = field(default_factory=lambda: defaultdict(list))
    refused: set[str] = field(default_factory=set)
    log: list[tuple[str, str]] = field(default_factory=list)  # kind, what it named
    corrupt: bool = False  # what arrives is not what was sent
    page_size: int = 100
    on: dict[str, Any] = field(default_factory=dict)  # kind → called before the answer

    def copies(self) -> list[Stored]:
        return [f for f in self.files.values() if f.marks.get("herdBackup") == "copy"]

    def folders(self) -> list[Stored]:
        return [f for f in self.files.values() if f.mime == FOLDER]

    def kinds(self) -> list[str]:
        return [kind for kind, _ in self.log]

    def reset(self) -> None:
        self.__dict__.update(UploadState().__dict__)


def _error(status: int, reason: str) -> Response:
    return JSONResponse({"error": {"code": status, "errors": [{"reason": reason}]}}, status)


def _before(state: UploadState, request: Request, kind: str, named: str = "") -> Response | None:
    state.log.append((kind, named))
    hook = state.on.get(kind)
    if hook is not None:
        hook()
    if request.headers.get("authorization", "").removeprefix("Bearer ") in state.refused:
        return _error(401, "authError")
    if state.script[kind] and state.script[kind][0][1] != "lost":
        return _error(*state.script[kind].pop(0))
    return None


def _app(state: UploadState) -> Starlette:
    def gone(file: Stored) -> bool:
        """In the bin, itself or with its folder."""
        parents = [state.files.get(parent) for parent in file.parents]
        return file.trashed or any(p is not None and gone(p) for p in parents)

    async def files(request: Request) -> Response:
        if request.method == "POST":
            refused = _before(state, request, "folder")
            meta = json.loads(await request.body())
            if refused is None:
                made = _made(state, meta)
            return refused or JSONResponse(made.resource())
        refused = _before(state, request, "list")
        if refused is not None:
            return refused
        q = request.query_params["q"]
        marks, parent = _MARK.findall(q), _PARENT.search(q)
        found = [
            f
            for f in state.files.values()
            if not gone(f)
            and all(f.marks.get(k) == v for k, v in marks)
            and (parent is None or parent[1] in f.parents)
        ]
        size = min(state.page_size, int(request.query_params["pageSize"]))
        start = int(request.query_params.get("pageToken", "p0")[1:])
        body: dict[str, Any] = {"files": [f.resource() for f in found[start : start + size]]}
        if start + size < len(found):
            body["nextPageToken"] = f"p{start + size}"
        return JSONResponse(body)

    async def one(request: Request) -> Response:
        file_id = request.path_params["file_id"]
        media = request.query_params.get("alt") == "media"
        kinds = {"DELETE": "delete", "PATCH": "keep"}
        kind = kinds.get(request.method, "media" if media else "get")
        refused = _before(state, request, kind, file_id)
        if refused is not None:
            return refused
        found = state.files.get(file_id)
        if found is None:
            return _error(404, "notFound")
        if kind == "delete":
            del state.files[file_id]
            return Response(status_code=204)
        if kind == "keep":
            found.marks.update(json.loads(await request.body())["appProperties"])
        if kind in ("get", "keep"):
            return JSONResponse(found.resource())
        start, end = request.headers["range"].removeprefix("bytes=").split("-")
        return Response(found.content[int(start) : int(end) + 1], 206)

    async def begin(request: Request) -> Response:
        refused = _before(state, request, "begin")
        if refused is not None:
            return refused
        assert request.query_params["uploadType"] == "resumable"
        name = uuid4().hex
        size = int(request.headers["x-upload-content-length"])
        state.uploads[name] = Upload(json.loads(await request.body()), size)
        address = f"{request.url.scheme}://{request.headers['host']}/upload/session/{name}"
        return Response(status_code=200, headers={"location": address})

    async def put(request: Request) -> Response:
        name = request.path_params["name"]
        piece, told = await request.body(), request.headers["content-range"]
        refused = _before(state, request, "put", told)
        if refused is not None:
            return refused
        upload = state.uploads.get(name)
        if upload is None:
            return _error(404, "notFound")
        if piece:
            first, last = told.removeprefix("bytes ").split("/")[0].split("-")
            whole = int(last) + 1 == upload.size
            if int(first) != len(upload.content) or (len(piece) % UNIT and not whole):
                return _error(400, "badRequest")
            upload.content += piece
        if state.script["put"] and piece:
            state.script["put"].pop(0)
            return _error(503, "backendError")
        if len(upload.content) < upload.size:
            held = len(upload.content)
            return Response(
                status_code=308, headers={"range": f"bytes=0-{held - 1}"} if held else {}
            )
        found = _made(state, upload.meta, bytes(upload.content))
        if state.corrupt:
            found.digest = "0" * 64
        return JSONResponse(found.resource())

    async def control(request: Request) -> Response:
        if request.method == "POST":
            state.reset()
        copies = [
            {
                "name": c.name,
                "size": len(c.content),
                "begins": c.content[:8].decode("ascii", "replace"),
            }
            for c in state.copies()
        ]
        return JSONResponse({"copies": copies})

    base = "/drive/v3/files"
    return Starlette(
        routes=[
            Route("/_stub/log", control, methods=["GET"]),
            Route("/_stub/reset", control, methods=["POST"]),
            Route(base, files, methods=["GET", "POST"]),
            Route(base + "/{file_id}", one, methods=["GET", "PATCH", "DELETE"]),
            Route("/upload/drive/v3/files", begin, methods=["POST"]),
            Route("/upload/session/{name}", put, methods=["PUT"]),
        ]
    )


def _made(state: UploadState, meta: dict[str, Any], content: bytes = b"") -> Stored:
    made = Stored(
        "f" + uuid4().hex,
        meta["name"],
        meta["mimeType"],
        meta.get("appProperties", {}),
        meta.get("parents", ["root"]),
        content,
    )
    state.files[made.id] = made
    return made


class UploadStub(HttpsStub):
    def __init__(self) -> None:
        self.state = UploadState()
        super().__init__(_app(self.state), ["drive.test"])

    @property
    def origin(self) -> str:
        return f"https://drive.test:{self.port}"


def main() -> None:
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n\n")[0])
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, required=True)
    parser.add_argument("--certfile", required=True)
    parser.add_argument("--keyfile", required=True)
    parser.add_argument("--name", default="localhost", help="the host name clients use")
    args = parser.parse_args()
    uvicorn.run(
        _app(UploadState()),
        host=args.host,
        port=args.port,
        log_level="warning",
        ssl_certfile=args.certfile,
        ssl_keyfile=args.keyfile,
    )


if __name__ == "__main__":
    main()
