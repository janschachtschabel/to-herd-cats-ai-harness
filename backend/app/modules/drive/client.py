"""The read-only Google Drive client (plan M11 task 2, decisions 7 to 9): Drive API v3
on `core/google_api.call`, one access per client.

- Read only: the scope is `drive.readonly` (decision 8); nothing here writes.
- Every call carries `supportsAllDrives=true` and every listing
  `includeItemsFromAllDrives=true` with `corpora=allDrives`, so files of shared drives
  are found; `files.export` takes `mimeType` alone (Google documents no other
  parameter for it, and the file's id reaches a shared drive's file anyway).
- Every id, page token and search text has its fixed form before it reaches an
  address or a query (`drive/ids.py`, `InvalidId`, `InvalidQuery`; I11).
- `get`: a file Google refuses (403 without a reason to wait) and one it does not know
  (404) are the same, None; waiting is `Throttled`, never "no such file". `download`
  and `export` say both with `FileUnavailable`.
- A listing naming a folder Google does not find or lets her not read answers 404
  (to be confirmed against real Google at J1, review R2-3): `children` says
  `FileUnavailable`; `search` finds such folders by `get` (at most `MAX_FOLDERS`
  requests, `CHECKS_AT_ONCE` at a time), drops them and asks once more; a folder it
  could not judge is dropped too and makes the answer `truncated` (never a failure;
  waiting and a refused access still raise). `Listing.dropped` names the folders
  left out: later pages are asked without them. A later page that meets a 404 is
  empty and `truncated`. `incompleteSearch` from Google makes it `truncated` too
  (R2-4).
- Every answer is bounded: metadata and listings by `META_BYTES`, contents by the
  caller's `max_bytes` (counted after unpacking; a size Google states beyond it is
  `TooLarge` before anything is asked; an export Google refuses as beyond its own
  limit, 403 `exportSizeLimitExceeded`, is `TooLarge` too, review M11 R6-3, J1).
- `download_to` writes a stored file into an open file slice by slice (a copy as an
  attachment, plan M5 rest task 9: up to `HERD_ATTACHMENT_MAX_BYTES`, never whole in
  memory), in a time of its caller's own.
- `about_user`: the account's `permissionId` (task 3, `identity.py`).
- `subfolders` (the walk of a linked folder) and `find` (a name in a whole account)
  serve task 5.
- Errors carry `google.*` codes only; a file's name never reaches an error or a log.
"""

import asyncio
import re
from collections.abc import Sequence
from dataclasses import replace
from typing import IO

from app.core.google_api import (
    ACCOUNT_REFUSED,
    Answer,
    GoogleAccess,
    GoogleError,
    NotAuthorized,
    Throttled,
    TooLarge,
    Unavailable,
    call,
)
from app.core.google_api import json_of as _json_of
from app.core.google_transport import Into, reason_of
from app.modules.drive import ids, metrics
from app.modules.drive.ids import MAX_FOLDERS, InvalidId, InvalidQuery
from app.modules.drive.remote import Listing, RemoteFile, from_json, listing_from

__all__ = [
    "DRIVE_BASE",
    "MAX_FOLDERS",
    "DriveClient",
    "FileUnavailable",
    "InvalidId",
    "InvalidQuery",
    "Listing",
]

DRIVE_BASE = "https://www.googleapis.com/drive/v3"
SCOPE = "https://www.googleapis.com/auth/drive.readonly"
META_BYTES = 1024 * 1024
PAGE_SIZE = 100
FIELDS = "id,name,mimeType,size,modifiedTime,parents"
ALL_DRIVES = {"supportsAllDrives": "true"}
LISTING = {**ALL_DRIVES, "includeItemsFromAllDrives": "true", "corpora": "allDrives"}
INVALID = "google.invalid_answer"
CHECKS_AT_ONCE = 8
EXPORT_LIMIT = "exportSizeLimitExceeded"
_SUBJECT = re.compile(r"[A-Za-z0-9_-]{1,128}")
_MIME = re.compile(r"[a-z]+/[a-z0-9][a-z0-9.+-]{0,126}")


class FileUnavailable(GoogleError):
    """The file is not there for this access: missing or forbidden, one answer."""

    code = "google.file_unavailable"


class DriveClient:
    def __init__(
        self,
        access: GoogleAccess,
        *,
        base: str = DRIVE_BASE,
        page_size: int = PAGE_SIZE,
        seconds: float = 20.0,
    ) -> None:
        self.access = access
        self.base = base.rstrip("/")
        self.page_size = page_size
        self.seconds = seconds

    async def about_user(self) -> str:
        """The `permissionId` of the account the access reaches (task 3: which Google
        account a consent reached); an answer without one in its fixed form is
        `google.invalid_answer`."""
        answer = await self._call(
            "about", f"{self.base}/about", {"fields": "user(permissionId)"}, 64_000
        )
        found = _json_of(answer.body)
        user = found.get("user") if isinstance(found, dict) else None
        subject = user.get("permissionId") if isinstance(user, dict) else None
        if not isinstance(subject, str) or _SUBJECT.fullmatch(subject) is None:
            raise Unavailable(INVALID)
        return subject

    async def get(self, file_id: str) -> RemoteFile | None:
        url = f"{self.base}/files/{ids.file_id(file_id)}"
        answer = await self._call(
            "get", url, {**ALL_DRIVES, "fields": FIELDS}, META_BYTES, (403, 404)
        )
        if answer.status in (403, 404):
            return None
        found = from_json(_json_of(answer.body))
        if found is None:
            raise Unavailable(INVALID)
        return found

    async def children(self, folder_id: str, page: str | None) -> Listing:
        found = await self._list(ids.children_query(folder_id), page)
        if found is None:
            raise FileUnavailable()
        return found

    async def subfolders(self, folder_ids: Sequence[str], page: str | None) -> Listing | None:
        """The folders directly within the folders (task 5's walk, at most
        `MAX_FOLDERS` a request); None when Google says one of them is gone."""
        return await self._list(ids.subfolder_query(folder_ids), page)

    async def find(self, text: str, folder_id: str | None, page: str | None) -> Listing:
        """Files whose name holds `text`, in the folder if one is named (task 5:
        picking from a whole account)."""
        found = await self._list(ids.name_query(text, folder_id), page)
        if found is None:
            raise FileUnavailable()
        return found

    async def search(self, text: str, folder_ids: Sequence[str], page: str | None) -> Listing:
        """Files within the folders (directly; task 5 names the walked ones) whose text
        holds `text`; at most `MAX_FOLDERS` folders a request (`InvalidQuery`). Gone
        folders are dropped (see the module's docstring)."""
        found = await self._list(ids.search_query(text, folder_ids), page)
        if found is not None:
            return found
        if page is not None:
            return Listing((), None, truncated=True)
        alive, unsettled = await self._settle(folder_ids)
        dropped = tuple(f for f in folder_ids if f not in alive)
        if not alive:
            return Listing((), None, truncated=unsettled, dropped=dropped)
        again = await self._list(ids.search_query(text, alive), None)
        if again is None:
            return Listing((), None, truncated=True, dropped=tuple(folder_ids))
        return replace(again, truncated=again.truncated or unsettled, dropped=dropped)

    async def _settle(self, folder_ids: Sequence[str]) -> tuple[list[str], bool]:
        """The folders `get` still finds, and whether any could not be judged."""
        alive: list[str] = []
        unsettled = False
        for at in range(0, len(folder_ids), CHECKS_AT_ONCE):
            batch = list(folder_ids[at : at + CHECKS_AT_ONCE])
            answers = await asyncio.gather(*map(self.get, batch), return_exceptions=True)
            for folder, answer in zip(batch, answers, strict=True):
                if isinstance(answer, Throttled | NotAuthorized) or (
                    isinstance(answer, GoogleError) and answer.code == ACCOUNT_REFUSED
                ):
                    raise answer
                if isinstance(answer, GoogleError):
                    unsettled = True
                elif isinstance(answer, BaseException):
                    raise answer
                elif answer is not None:
                    alive.append(folder)
        return alive, unsettled

    async def export(self, file: RemoteFile, as_mime: str, max_bytes: int) -> bytes:
        """A Google Docs, Sheets or Slides file as `as_mime` (Google's export)."""
        if _MIME.fullmatch(as_mime) is None:
            raise ValueError("not a MIME type")
        url = f"{self.base}/files/{ids.file_id(file.id)}/export"
        answer = await self._call("export", url, {"mimeType": as_mime}, max_bytes, (403, 404))
        if answer.status == 403 and reason_of(_json_of(answer.body)) == EXPORT_LIMIT:
            raise TooLarge()  # Google's own export limit (review M11 R6-3; J1)
        return self._content(answer)

    async def download(self, file: RemoteFile, max_bytes: int) -> bytes:
        """A stored file's bytes (`alt=media`)."""
        if file.size is not None and file.size > max_bytes:
            raise TooLarge()
        url = f"{self.base}/files/{ids.file_id(file.id)}"
        answer = await self._call(
            "download", url, {**ALL_DRIVES, "alt": "media"}, max_bytes, (403, 404)
        )
        return self._content(answer)

    async def download_to(
        self, file: RemoteFile, into: IO[bytes], max_bytes: int, *, seconds: float
    ) -> None:
        """A stored file's bytes written into `into`, within `seconds` in all."""
        if file.size is not None and file.size > max_bytes:
            raise TooLarge()

        async def write(chunk: bytes) -> None:
            await asyncio.to_thread(into.write, chunk)

        url = f"{self.base}/files/{ids.file_id(file.id)}"
        media = {**ALL_DRIVES, "alt": "media"}
        self._content(
            await self._call(
                "download", url, media, max_bytes, (403, 404), seconds=seconds, into=write
            )
        )

    async def _list(self, query: str, page: str | None) -> Listing | None:
        """A page of the listing; None when Google says a folder it names is gone."""
        params = {
            **LISTING,
            "q": query,
            "pageSize": str(self.page_size),
            "fields": f"nextPageToken,incompleteSearch,files({FIELDS})",
        }
        if page is not None:
            params["pageToken"] = ids.page_token(page)
        answer = await self._call("list", f"{self.base}/files", params, META_BYTES, (404,))
        if answer.status == 404:
            return None
        found = listing_from(_json_of(answer.body))
        if found is None:
            raise Unavailable(INVALID)
        return found

    @staticmethod
    def _content(answer: Answer) -> bytes:
        if answer.status in (403, 404):
            raise FileUnavailable()
        return answer.body

    async def _call(
        self,
        op: str,
        url: str,
        params: dict[str, str],
        max_bytes: int,
        allow: tuple[int, ...] = (),
        *,
        seconds: float | None = None,
        into: Into | None = None,
    ) -> Answer:
        """One request, counted by `op` and its outcome (`metrics.py`, never an id)."""
        try:
            answer = await call(
                self.access,
                "GET",
                url,
                params=params,
                max_bytes=max_bytes,
                seconds=self.seconds if seconds is None else seconds,
                allow=allow,
                into=into,
            )
        except GoogleError as failed:
            metrics.call(op, metrics.outcome_of(failed.code))
            raise
        metrics.call(op, "missing" if answer.status in (403, 404) else "ok")
        return answer
