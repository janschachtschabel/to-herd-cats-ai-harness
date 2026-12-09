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
- Every answer is bounded: metadata and listings by `META_BYTES`, contents by the
  caller's `max_bytes` (counted after unpacking; a size Google states beyond it is
  `TooLarge` before anything is asked).
- Errors carry `google.*` codes only; a file's name never reaches an error or a log.
"""

import re
from collections.abc import Sequence

from app.core.google_api import Answer, GoogleAccess, GoogleError, TooLarge, Unavailable, call
from app.core.google_api import json_of as _json_of
from app.modules.drive import ids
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

    async def get(self, file_id: str) -> RemoteFile | None:
        url = f"{self.base}/files/{ids.file_id(file_id)}"
        answer = await self._call(url, {**ALL_DRIVES, "fields": FIELDS}, META_BYTES, (403, 404))
        if answer.status in (403, 404):
            return None
        found = from_json(_json_of(answer.body))
        if found is None:
            raise Unavailable(INVALID)
        return found

    async def children(self, folder_id: str, page: str | None) -> Listing:
        return await self._list(ids.children_query(folder_id), page)

    async def search(self, text: str, folder_ids: Sequence[str], page: str | None) -> Listing:
        """Files within the folders (directly; task 5 names the walked ones) whose text
        holds `text`; at most `MAX_FOLDERS` folders a request (`InvalidQuery`)."""
        return await self._list(ids.search_query(text, folder_ids), page)

    async def export(self, file: RemoteFile, as_mime: str, max_bytes: int) -> bytes:
        """A Google Docs, Sheets or Slides file as `as_mime` (Google's export)."""
        if _MIME.fullmatch(as_mime) is None:
            raise ValueError("not a MIME type")
        url = f"{self.base}/files/{ids.file_id(file.id)}/export"
        answer = await self._call(url, {"mimeType": as_mime}, max_bytes, (403, 404))
        return self._content(answer)

    async def download(self, file: RemoteFile, max_bytes: int) -> bytes:
        """A stored file's bytes (`alt=media`)."""
        if file.size is not None and file.size > max_bytes:
            raise TooLarge()
        url = f"{self.base}/files/{ids.file_id(file.id)}"
        answer = await self._call(url, {**ALL_DRIVES, "alt": "media"}, max_bytes, (403, 404))
        return self._content(answer)

    async def _list(self, query: str, page: str | None) -> Listing:
        params = {
            **LISTING,
            "q": query,
            "pageSize": str(self.page_size),
            "fields": f"nextPageToken,files({FIELDS})",
        }
        if page is not None:
            params["pageToken"] = ids.page_token(page)
        answer = await self._call(f"{self.base}/files", params, META_BYTES)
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
        url: str,
        params: dict[str, str],
        max_bytes: int,
        allow: tuple[int, ...] = (),
    ) -> Answer:
        return await call(
            self.access,
            "GET",
            url,
            params=params,
            max_bytes=max_bytes,
            seconds=self.seconds,
            allow=allow,
        )
