"""Google Drive as a place for backup copies: Drive API v3 on `core/google_api.call`,
with the scope `drive.file`, which reaches only what this app made there itself (Google
calls it non-sensitive: no review of the app, unlike `drive.readonly`).

- One folder (`FOLDER_NAME`), found by its id, else by the mark in its `appProperties`,
  else made; a trashed one counts as gone. A copy is `<archive>.enc` in it, marked with
  the id of the key that opens it and when its backup was made.
- Uploads are resumable (Google's "resumable" protocol): `begin` gives the session's
  address, `put` one piece at an offset, `standing` asks how much arrived. The session's
  address opens the upload to whoever has it: never in a repr, a log or a row.
- A full Drive (403 `storageQuotaExceeded`) has a code of its own.
- Errors carry `google.*` codes, or `backup_drive.*` for what is ours to explain.
"""

import json
import re
from collections.abc import Collection, Mapping
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

from app.core.google_api import GOOGLE_ORIGINS, Answer, GoogleAccess, call, json_of, judged
from app.core.google_transport import Unavailable, reason_of
from app.modules.drive import ids

BASE = "https://www.googleapis.com/drive/v3"
UPLOAD_BASE = "https://www.googleapis.com/upload/drive/v3"
ORIGINS: tuple[str, ...] = GOOGLE_ORIGINS
SCOPE = "https://www.googleapis.com/auth/drive.file"
FOLDER_NAME = "To Herd Cats Backups"
SUFFIX = ".enc"
SEALED_MIME = "application/octet-stream"
MARK, KEY, MADE = "herdBackup", "key", "created"

META_BYTES = 1024 * 1024
META_SECONDS = 20.0
PIECE_SECONDS = 180.0  # one piece up or down, on a slow line too
PAGE_SIZE = 100
MAX_COPIES = 1000  # read at most; `keep` is far below
FIELDS = "id,name,size,trashed,mimeType,appProperties,sha256Checksum"
FULL = "backup_drive.drive_full"
GONE = "backup_drive.copy_gone"
INVALID = "google.invalid_answer"
_RECEIVED = re.compile(r"bytes=0-(\d{1,15})")
_KEY = re.compile(r"[0-9a-f]{16}")
_JSON = {"Content-Type": "application/json; charset=UTF-8"}


class SessionGone(Exception):
    """The upload's session is no longer known: begin anew."""


@dataclass(frozen=True, slots=True)
class Copy:
    id: str
    archive: str = field(repr=False)  # the archive's name, without our ending
    size: int
    made_at: datetime
    key_id: str
    sha256: str | None = None


@dataclass(frozen=True, slots=True)
class Progress:
    """`received` bytes arrived; `done` once Google made the file of them."""

    received: int
    done: Copy | None = None


@dataclass(frozen=True, slots=True)
class Session:
    url: str = field(repr=False)
    size: int


class CopiesClient:
    def __init__(self, access: GoogleAccess) -> None:
        self.access = access

    async def _call(
        self,
        method: str,
        url: str,
        params: Mapping[str, str] | None = None,
        *,
        body: Mapping[str, Any] | None = None,
        allow: Collection[int] = (),
    ) -> Answer:
        answer = await call(
            self.access,
            method,
            url,
            params=params,
            max_bytes=META_BYTES,
            seconds=META_SECONDS,
            content=None if body is None else json.dumps(body).encode(),
            headers=_JSON if body is not None else None,
            judge=False,
        )
        return _judged(answer, allow)

    async def folder(self, known: str | None) -> str:
        """The id of our folder: the known one while it is there, else a marked one,
        else a new one."""
        if known is not None:
            params = {"fields": FIELDS}
            found = await self._call("GET", _file(known), params, allow=(403, 404))
            if found.status < 300 and _is_folder(json_of(found.body)):
                return known
        query = f"{_marked('folder')} and mimeType = {ids.quoted(ids.FOLDER_MIME)}"
        params = {"q": query, "pageSize": "1", "fields": "files(id)", "orderBy": "createdTime"}
        listed = _files(json_of((await self._call("GET", f"{BASE}/files", params)).body))
        if listed:
            return _id_of(listed[0])
        made = await self._call(
            "POST",
            f"{BASE}/files",
            {"fields": "id"},
            body={
                "name": FOLDER_NAME,
                "mimeType": ids.FOLDER_MIME,
                "appProperties": {MARK: "folder"},
            },
        )
        return _id_of(json_of(made.body))

    async def copies(self, folder_id: str) -> list[Copy]:
        """Every copy in the folder, newest backup first; whatever else lies there or
        cannot be read as ours is left out (and so never deleted)."""
        query = f"{_marked('copy')} and {ids.quoted(ids.file_id(folder_id))} in parents"
        found: list[Copy] = []
        page: str | None = None
        while len(found) < MAX_COPIES:
            params = {
                "q": query,
                "pageSize": str(PAGE_SIZE),
                "fields": f"nextPageToken,files({FIELDS})",
            }
            if page is not None:
                params["pageToken"] = page
            data = json_of((await self._call("GET", f"{BASE}/files", params)).body)
            found += [copy for copy in map(copy_of, _files(data)) if copy is not None]
            token = data.get("nextPageToken") if isinstance(data, dict) else None
            if not isinstance(token, str):
                break
            try:
                page = ids.page_token(token)
            except ids.InvalidId:
                raise Unavailable(INVALID) from None
        return sorted(found, key=lambda copy: (copy.made_at, copy.id), reverse=True)

    async def copy(self, file_id: str) -> Copy:
        answer = await self._call("GET", _file(file_id), {"fields": FIELDS}, allow=(403, 404))
        found = copy_of(json_of(answer.body)) if answer.status < 300 else None
        if found is None:
            raise Unavailable(GONE)
        return found

    async def delete(self, file_id: str) -> None:
        """For good, past the bin; one that is gone already is no failure."""
        await self._call("DELETE", _file(file_id), allow=(404,))

    async def begin(
        self, folder_id: str, archive: str, made_at: datetime, key_id: str, size: int
    ) -> Session:
        answer = await call(
            self.access,
            "POST",
            f"{UPLOAD_BASE}/files",
            params={"uploadType": "resumable", "fields": FIELDS},
            max_bytes=META_BYTES,
            seconds=META_SECONDS,
            content=json.dumps(
                {
                    "name": archive + SUFFIX,
                    "parents": [ids.file_id(folder_id)],
                    "mimeType": SEALED_MIME,
                    "appProperties": {MARK: "copy", KEY: key_id, MADE: made_at.isoformat()},
                }
            ).encode(),
            headers={
                **_JSON,
                "X-Upload-Content-Type": SEALED_MIME,
                "X-Upload-Content-Length": str(size),
            },
            judge=False,
        )
        _judged(answer)
        if answer.location is None:
            raise Unavailable(INVALID)
        return Session(answer.location, size)

    async def put(self, session: Session, offset: int, piece: bytes) -> Progress:
        last = offset + len(piece) - 1
        return await self._sent(session, f"bytes {offset}-{last}/{session.size}", piece)

    async def standing(self, session: Session) -> Progress:
        return await self._sent(session, f"bytes */{session.size}", b"")

    async def _sent(self, session: Session, content_range: str, piece: bytes) -> Progress:
        answer = await call(
            self.access,
            "PUT",
            session.url,
            max_bytes=META_BYTES,
            seconds=PIECE_SECONDS,
            content=piece,
            headers={"Content-Type": SEALED_MIME, "Content-Range": content_range},
            judge=False,
        )
        if answer.status in (404, 410):
            raise SessionGone
        if _judged(answer, (308,)).status == 308:
            arrived = _RECEIVED.fullmatch(answer.received or "")
            return Progress(int(arrived[1]) + 1 if arrived else 0)
        done = copy_of(json_of(answer.body))
        if done is None:
            raise Unavailable(INVALID)
        return Progress(session.size, done)

    async def read(self, file_id: str, start: int, end: int) -> bytes:
        """The bytes `start` to `end` (exclusive) of a copy."""
        answer = await call(
            self.access,
            "GET",
            _file(file_id),
            params={"alt": "media"},
            max_bytes=end - start,
            seconds=PIECE_SECONDS,
            headers={"Range": f"bytes={start}-{end - 1}"},
            judge=False,
        )
        if answer.status == 404:
            raise Unavailable(GONE)
        body = _judged(answer).body
        if len(body) != end - start:
            raise Unavailable(INVALID)
        return body


def _judged(answer: Answer, allow: Collection[int] = ()) -> Answer:
    if answer.status == 403 and reason_of(json_of(answer.body)) == "storageQuotaExceeded":
        raise Unavailable(FULL)
    return judged(answer, allow)


def _file(file_id: str) -> str:
    return f"{BASE}/files/{ids.file_id(file_id)}"


def _marked(value: str) -> str:
    return (
        f"appProperties has {{ key={ids.quoted(MARK)} and value={ids.quoted(value)} }}"
        " and trashed = false"
    )


def _files(data: object) -> list[object]:
    files = data.get("files") if isinstance(data, dict) else None
    if not isinstance(files, list):
        raise Unavailable(INVALID)
    return files


def _id_of(data: object) -> str:
    try:
        return ids.file_id(str(data["id"])) if isinstance(data, dict) else ids.file_id("")
    except (KeyError, ids.InvalidId):
        raise Unavailable(INVALID) from None


def _is_folder(data: object) -> bool:
    return (
        isinstance(data, dict)
        and data.get("mimeType") == ids.FOLDER_MIME
        and data.get("trashed") is False
    )


def copy_of(data: object) -> Copy | None:
    """A file of Google's answer as one of our copies, or None when it is none."""
    if not isinstance(data, dict) or data.get("trashed") is True:
        return None
    marks, name, digest = data.get("appProperties"), data.get("name"), data.get("sha256Checksum")
    if not isinstance(marks, dict) or marks.get(MARK) != "copy" or not isinstance(name, str):
        return None
    try:
        made_at = datetime.fromisoformat(str(marks.get(MADE)))
        size = int(str(data.get("size")))
        file_id = _id_of(data)
    except (ValueError, Unavailable):
        return None
    key_id = str(marks.get(KEY))
    if made_at.tzinfo is None or size < 0 or _KEY.fullmatch(key_id) is None:
        return None
    archive = name.removesuffix(SUFFIX)[:120]
    return Copy(
        file_id, archive, size, made_at, key_id, digest if isinstance(digest, str) else None
    )
