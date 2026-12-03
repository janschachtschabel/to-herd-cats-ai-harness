"""Reading a Google calendar (plan M10 task 14): pages of changes and whole series.

- `read_page`: one page of `events.list` (`singleEvents` false: a series is its master
  and its exceptions), from the link's `syncToken` or everything, `pageToken` for the
  next page (410: `TokenExpired`). Every series a page touches (its master or any of
  its exceptions) becomes one remote object, read whole (`read_group`) once per page;
  a single event, or a deleted master, is its own object as listed (no further read).
- `read_group`: the master by id (Google answers a deleted one as `cancelled`; 404 or
  410: gone) and, for a series, its exceptions by the series' `iCalUID`
  (`events.list?iCalUID=`, cancelled ones included), at most `GROUP_PAGES` pages.
"""

from typing import Any
from urllib.parse import quote

from app.modules.calendars.sync.google.client import GoogleClient, Json
from app.modules.calendars.sync.google.mapping import Group, cancelled, to_local
from app.modules.calendars.sync.provider import Changes, LinkState, RemoteItem, TokenExpired

GROUP_PAGES = 5
GROUP_PAGE_SIZE = 250


def events_path(cal_id: str) -> str:
    return f"/calendars/{quote(cal_id, safe='')}/events"


def event_path(cal_id: str, event_id: str) -> str:
    return f"{events_path(cal_id)}/{quote(event_id, safe='')}"


def _items(data: Json | None) -> list[Json]:
    found = data.get("items") if data is not None else None
    if not isinstance(found, list):
        return []
    return [i for i in found if isinstance(i, dict) and isinstance(i.get("id"), str)]


def _word(data: Json | None, key: str) -> str | None:
    value = data.get(key) if data is not None else None
    return value if isinstance(value, str) and value else None


async def exceptions_of(client: GoogleClient, cal_id: str, master: Json) -> tuple[Json, ...]:
    uid = master.get("iCalUID")
    if not isinstance(uid, str) or not uid:
        return ()
    found: list[Json] = []
    page: str | None = None
    for _ in range(GROUP_PAGES):
        query: dict[str, Any] = {"iCalUID": uid, "maxResults": str(GROUP_PAGE_SIZE)}
        if page is not None:
            query["pageToken"] = page
        reply = await client.send("GET", events_path(cal_id), query=query)
        found += [i for i in _items(reply.data) if i.get("recurringEventId") == master["id"]]
        page = _word(reply.data, "nextPageToken")
        if page is None:
            break
    return tuple(found)


async def read_group(client: GoogleClient, cal_id: str, master_id: str) -> Group | None:
    """The series (or single event) as Google holds it now; None when it is gone."""
    reply = await client.send("GET", event_path(cal_id, master_id), allow=(404, 410))
    master = reply.data
    if reply.status in (404, 410) or master is None or not isinstance(master.get("id"), str):
        return None
    return await _whole(client, cal_id, master)


async def _whole(client: GoogleClient, cal_id: str, master: Json) -> Group:
    if cancelled(master) or not master.get("recurrence"):
        return Group(master)
    return Group(master, await exceptions_of(client, cal_id, master))


async def read_page(
    client: GoogleClient, link: LinkState, page: str | None, page_size: int
) -> Changes:
    query: dict[str, Any] = {"maxResults": str(page_size)}  # `singleEvents` false
    if link.sync_token is not None:
        query["syncToken"] = link.sync_token
    if page is not None:
        query["pageToken"] = page
    reply = await client.send("GET", events_path(link.remote_id), query=query, allow=(410,))
    if reply.status == 410:
        raise TokenExpired()
    items: list[RemoteItem] = []
    seen: set[str] = set()
    for listed in _items(reply.data):
        series = listed.get("recurringEventId")
        master_id = series if isinstance(series, str) and series else str(listed["id"])
        if master_id in seen:
            continue
        seen.add(master_id)
        if master_id == listed["id"]:
            group = await _whole(client, link.remote_id, listed)
        else:
            found = await read_group(client, link.remote_id, master_id)
            if found is None:  # the series is gone: so is the object
                items.append(RemoteItem(master_id, None, deleted=True))
                continue
            group = found
        items.append(to_local(group, zone=link.time_zone))
    next_page = _word(reply.data, "nextPageToken")
    next_token = None if next_page is not None else _word(reply.data, "nextSyncToken")
    return Changes(items, next_page, next_token)
