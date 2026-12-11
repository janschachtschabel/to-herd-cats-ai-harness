"""Reading a Google calendar (plan M10 task 14): pages of changes and whole series.

- `read_page`: one page of `events.list` (`singleEvents` false: a series is its master
  and its exceptions; `PAGE_SIZE` items, so a page with all its series stays within
  the client's `MAX_REQUESTS`, review R14-11), from the link's `syncToken` or
  everything, `pageToken` for the next page (410: `TokenExpired`; 404: the calendar is
  gone at Google, `CalendarGone`, review R14-10; another refusal of the list:
  `Refused`). A single event, or a deleted master, is its own object as listed, read
  with no further request. Every series a page touches (a recurring master or any of
  its exceptions) becomes one remote object, read whole once per page by its
  `iCalUID` (`events.list?iCalUID=`, deleted ones included: the master and every
  exception in one request of up to `GROUP_PAGE_SIZE`; more pages only while the
  client has requests to spare, else the group is `cut`: counted `EXCEPTIONS_CUT`,
  lossy, review R14-13). An exception whose series is not in her calendar (an
  invitation to one occurrence of someone else's series) is a single event of its
  own under its own id, counted `LONE_INSTANCE`, never a deletion (review R14-9). A
  series Google refuses to read (400/403/404) is an item without a draft (skipped by
  the engine, never taken as gone), counted by its code.
- `read_group`: the master by id (Google answers a deleted one as `cancelled`; 404 or
  410: gone) and, for a series, its exceptions (`exceptions_of`).
"""

from collections import Counter
from typing import Any
from urllib.parse import quote

from app.modules.calendars.sync.google.client import GoogleClient, Json
from app.modules.calendars.sync.google.mapping import Group, cancelled, to_local
from app.modules.calendars.sync.provider import (
    CalendarGone,
    Changes,
    LinkState,
    Refused,
    RemoteItem,
    TokenExpired,
)

PAGE_SIZE = 40
GROUP_PAGES = 5
GROUP_PAGE_SIZE = 1000
EXCEPTIONS_CUT = "calendar_sync.exceptions_cut"
LONE_INSTANCE = "calendar_sync.lone_instance"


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


async def _by_uid(
    client: GoogleClient, cal_id: str, uid: str, spare: int
) -> tuple[list[Json], bool]:
    """Every event of `uid` in the calendar (deleted ones too), and whether more were
    left unread: a further page only while more than `spare` requests remain."""
    found: list[Json] = []
    page: str | None = None
    for _ in range(GROUP_PAGES):
        query: dict[str, Any] = {
            "iCalUID": uid,
            "maxResults": str(GROUP_PAGE_SIZE),
            "showDeleted": "true",
        }
        if page is not None:
            query["pageToken"] = page
        reply = await client.send("GET", events_path(cal_id), query=query)
        found += _items(reply.data)
        page = _word(reply.data, "nextPageToken")
        if page is None:
            return found, False
        if client.left <= spare:
            break
    return found, True


async def exceptions_of(
    client: GoogleClient, cal_id: str, master: Json, spare: int = 0
) -> tuple[tuple[Json, ...], bool]:
    uid = master.get("iCalUID")
    if not isinstance(uid, str) or not uid:
        return (), False
    found, cut = await _by_uid(client, cal_id, uid, spare)
    return tuple(i for i in found if i.get("recurringEventId") == master["id"]), cut


async def read_group(client: GoogleClient, cal_id: str, master_id: str) -> Group | None:
    """The series (or single event) as Google holds it now; None when it is gone."""
    reply = await client.send("GET", event_path(cal_id, master_id), allow=(404, 410))
    master = reply.data
    if reply.status in (404, 410) or master is None or not isinstance(master.get("id"), str):
        return None
    if cancelled(master) or not master.get("recurrence"):
        return Group(master)
    exceptions, cut = await exceptions_of(client, cal_id, master)
    return Group(master, exceptions, cut)


async def _touched(
    client: GoogleClient, cal_id: str, listed: Json, master_id: str, spare: int
) -> Group:
    """The group a listed recurring master or exception belongs to, from one listing
    by its `iCalUID`; an exception whose master the calendar lacks is its own."""
    uid = listed.get("iCalUID")
    found, cut = await _by_uid(client, cal_id, uid, spare) if isinstance(uid, str) else ([], False)
    master = next((i for i in found if i["id"] == master_id), None)
    if master is None:
        if master_id == listed["id"]:
            return Group(listed, (), cut)
        own = next((i for i in found if i["id"] == listed["id"]), listed)
        return Group({k: v for k, v in own.items() if k != "recurringEventId"})
    exceptions = (i for i in found if i.get("recurringEventId") == master_id)
    if cancelled(master) or not master.get("recurrence"):
        return Group(master)
    return Group(master, tuple(exceptions), cut)


async def _object(
    client: GoogleClient, link: LinkState, listed: Json, master_id: str, spare: int
) -> tuple[RemoteItem, str | None]:
    """One listed object and what to count of it."""
    if master_id == listed["id"] and (cancelled(listed) or not listed.get("recurrence")):
        return to_local(Group(listed), zone=link.time_zone, identity=link.identity), None
    try:
        group = await _touched(client, link.remote_id, listed, master_id, spare)
    except Refused as refused:
        return RemoteItem(master_id, None), refused.code
    item = to_local(group, zone=link.time_zone, identity=link.identity)
    if group.master.get("id") != master_id:
        return item, LONE_INSTANCE
    return item, EXCEPTIONS_CUT if group.cut else None


async def read_page(
    client: GoogleClient, link: LinkState, page: str | None, page_size: int
) -> Changes:
    query: dict[str, Any] = {"maxResults": str(page_size)}  # `singleEvents` false
    if link.sync_token is not None:
        query["syncToken"] = link.sync_token
    if page is not None:
        query["pageToken"] = page
    path = events_path(link.remote_id)
    reply = await client.send("GET", path, query=query, allow=(404, 410))
    if reply.status == 410:
        raise TokenExpired()
    if reply.status == 404:
        raise CalendarGone()
    listed = _items(reply.data)
    order: dict[str, Json] = {}
    for entry in listed:
        series = entry.get("recurringEventId")
        master_id = series if isinstance(series, str) and series else str(entry["id"])
        order.setdefault(master_id, entry)
    items: list[RemoteItem] = []
    notes: Counter[str] = Counter()
    for n, (master_id, entry) in enumerate(order.items()):
        item, note = await _object(client, link, entry, master_id, len(order) - n - 1)
        items.append(item)
        if note is not None:
            notes[note] += 1
    next_page = _word(reply.data, "nextPageToken")
    next_token = None if next_page is not None else _word(reply.data, "nextSyncToken")
    return Changes(items, next_page, next_token, counts=dict(notes))
