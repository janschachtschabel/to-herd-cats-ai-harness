"""The `google` provider (plan M10 task 14): Google Calendar API v3 through our own
client (`client.py`), fulfilling `SyncProvider` and `KnowsIdentity`.

- `calendars`: the person's calendar list (`users/me/calendarList`, readable ones:
  `minAccessRole=reader`), writable where she owns or writes it, with its zone.
- `identity`: the id of her primary calendar (`users/me/calendarList/primary`), the
  stable name of the account within the two scopes we ask for (`preset.py`); only its
  keyed digest is kept (`sync/identity.py`).
- `changes`, `put`, `delete`: `groups.py` (reading) and `writing.py`.

Each call opens one guarded HTTP client for its requests; the base is the API's
(`GOOGLE_BASE`), tests hand in the stub's.
"""

from app.modules.calendars.sync.google import groups, writing
from app.modules.calendars.sync.google.client import GoogleClient, Json
from app.modules.calendars.sync.provider import (
    Access,
    Changes,
    LinkState,
    OutItem,
    RemoteCalendar,
    Stored,
    Unavailable,
)

GOOGLE_BASE = "https://www.googleapis.com/calendar/v3"
PAGE_SIZE = 250
LIST_PAGES = 20
WRITABLE = {"owner", "writer"}
READABLE = WRITABLE | {"reader"}


def _calendar(entry: Json) -> RemoteCalendar | None:
    cal_id, role = entry.get("id"), entry.get("accessRole")
    if not isinstance(cal_id, str) or not cal_id or role not in READABLE:
        return None
    name = entry.get("summaryOverride") or entry.get("summary")
    zone = entry.get("timeZone")
    return RemoteCalendar(
        cal_id,
        name if isinstance(name, str) else "",
        role in WRITABLE,
        zone if isinstance(zone, str) else None,
    )


class GoogleProvider:
    def __init__(self, base: str = GOOGLE_BASE, page_size: int = PAGE_SIZE) -> None:
        self.base = base
        self.page_size = page_size

    def _client(self, access: Access) -> GoogleClient:
        return GoogleClient(self.base, access)

    async def calendars(self, access: Access) -> list[RemoteCalendar]:
        found: list[RemoteCalendar] = []
        page: str | None = None
        async with self._client(access) as client:
            for _ in range(LIST_PAGES):
                query = {"maxResults": str(self.page_size), "minAccessRole": "reader"}
                if page is not None:
                    query["pageToken"] = page
                reply = await client.send("GET", "/users/me/calendarList", query=query)
                data = reply.data or {}
                items = data.get("items")
                for entry in items if isinstance(items, list) else []:
                    made = _calendar(entry) if isinstance(entry, dict) else None
                    if made is not None:
                        found.append(made)
                token = data.get("nextPageToken")
                page = token if isinstance(token, str) and token else None
                if page is None:
                    break
        return found

    async def identity(self, access: Access) -> str:
        async with self._client(access) as client:
            reply = await client.send("GET", "/users/me/calendarList/primary")
        found = (reply.data or {}).get("id")
        if not isinstance(found, str) or not found:
            raise Unavailable("calendar_sync.invalid_answer")
        return found

    async def changes(self, access: Access, link: LinkState, page: str | None) -> Changes:
        async with self._client(access) as client:
            return await groups.read_page(client, link, page, self.page_size)

    async def put(
        self, access: Access, link: LinkState, item: OutItem, *, etag: str | None
    ) -> Stored:
        async with self._client(access) as client:
            return await writing.put(client, link, item, etag)

    async def delete(
        self, access: Access, link: LinkState, remote_id: str, *, etag: str | None
    ) -> None:
        async with self._client(access) as client:
            await writing.delete(client, link, remote_id, etag)
