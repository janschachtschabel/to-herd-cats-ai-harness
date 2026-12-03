"""Writing to a Google calendar (plan M10 task 14, decisions 14 and 15, I12, I13).

- `put` with no ETag inserts the event under our own id (`ids.event_id`, sent as
  `id`; Google keeps its own `iCalUID`, ours goes as `herdUid`). A 409 means the id is
  held: deleted (`cancelled`, Google never takes it again) is `RemoteIdGone`, live it
  is our own earlier attempt (a lost worker) and is updated, never made twice.
- `put` with an ETag reads the object (`groups.read_group`) and compares its group
  ETag (`mapping.group_etag`): another one, or the object gone, is
  `PreconditionFailed`; then the master is sent `PATCH` with `If-Match` its own ETag
  (412: `PreconditionFailed`). Times are sent whole (the other form of a time
  cleared), the recurrence always (empty for a single event).
- Overrides go to their instances (`mapping_out.exceptions_out`, `PATCH` the instance
  id, Google makes the exception); an EXDATE whose occurrence Google holds as a live
  exception cancels that instance (`DELETE`); an exception the draft no longer has
  goes back to its plain occurrence (`mapping_out.reverted`); an instance Google does
  not have (404) is left; a single event writes no exceptions.
- An event organised elsewhere (`organiser_is_self` false, I12): only her answer goes,
  her own attendee entry (`mapping_out.response_out`), on the master and each
  override that carries one; nothing else is sent.
- Every write asks Google to tell the attendees (`sendUpdates=all`, decision 15: the
  addresses alone ever reach Google). The ETag returned is the group's after the
  writes, from Google's answers.
- `delete` with an ETag compares it as `put` does; a deleted or unknown object is no
  failure.
"""

from typing import Any

from app.modules.calendars.ical.drafts import EventDraft
from app.modules.calendars.sync.google.client import GoogleClient
from app.modules.calendars.sync.google.groups import event_path, events_path, read_group
from app.modules.calendars.sync.google.mapping import Group, Json, cancelled, group_etag
from app.modules.calendars.sync.google.mapping_out import (
    exceptions_out,
    instance_of,
    response_out,
    reverted,
    to_remote,
)
from app.modules.calendars.sync.provider import (
    LinkState,
    OutItem,
    PreconditionFailed,
    RemoteIdGone,
    Stored,
)

SEND = {"sendUpdates": "all"}
_TIMES = ("date", "dateTime", "timeZone")


def _whole_times(body: dict[str, Any]) -> dict[str, Any]:
    """`start`/`end` with the other form cleared (a PATCH merges nested objects)."""
    for key in ("start", "end"):
        if key in body:
            body[key] = {name: None for name in _TIMES} | body[key]
    return body


async def _current(client: GoogleClient, cal: str, rid: str, etag: str | None) -> Group:
    group = await read_group(client, cal, rid)
    if group is None or cancelled(group.master):
        raise PreconditionFailed()
    if etag is not None and group_etag(group) != etag:
        raise PreconditionFailed()
    return group


async def _patch(
    client: GoogleClient, cal: str, event_id: str, body: dict[str, Any], held: Json | None
) -> Json:
    etag = held.get("etag") if held is not None else None
    reply = await client.send(
        "PATCH",
        event_path(cal, event_id),
        query=SEND,
        body=body,
        if_match=etag if isinstance(etag, str) else None,
    )
    return reply.data or {"id": event_id}


async def _patch_instance(
    client: GoogleClient, cal: str, event_id: str, body: dict[str, Any], held: dict[str, Json]
) -> None:
    """An instance's answer into `held`; one Google has no instance for (404) is left."""
    exception = held.get(event_id)
    etag = exception.get("etag") if exception is not None else None
    reply = await client.send(
        "PATCH",
        event_path(cal, event_id),
        query=SEND,
        body=body,
        if_match=etag if isinstance(etag, str) else None,
        allow=(404,),
    )
    if reply.status != 404:
        held[event_id] = reply.data or {"id": event_id}


async def _cancel(client: GoogleClient, cal: str, held: Json) -> Json:
    etag = held.get("etag")
    path = event_path(cal, str(held["id"]))
    await client.send(
        "DELETE",
        path,
        query=SEND,
        if_match=etag if isinstance(etag, str) else None,
        allow=(404, 410),
    )
    reply = await client.send("GET", path, allow=(404, 410))
    return reply.data or {**held, "status": "cancelled"}


async def _exceptions(
    client: GoogleClient, cal: str, draft: EventDraft, master_id: str, held: dict[str, Json]
) -> None:
    """The overrides onto their instances, EXDATEs and dropped overrides onto Google's
    exceptions; `held` (Google's exceptions by id) takes each answer. A single event
    has none (Google drops a series' exceptions with its recurrence)."""
    if draft.series.rrule is None and not draft.series.rdates:
        held.clear()
        return
    wanted = exceptions_out(draft, master_id, held)
    for out in wanted:
        await _patch_instance(client, cal, out.id, _whole_times(out.body), held)
    gone = {instance_of(master_id, draft.series, wall) for wall in draft.series.exdates}
    named = {out.id for out in wanted}
    for event_id, exception in list(held.items()):
        if event_id in named:
            continue
        if event_id in gone:
            if not cancelled(exception):
                held[event_id] = await _cancel(client, cal, exception)
            continue
        body = reverted(draft, exception)
        if body is not None:
            await _patch_instance(client, cal, event_id, _whole_times(body), held)


async def _update(client: GoogleClient, cal: str, item: OutItem, group: Group) -> Group:
    attendees = group.master.get("attendees")
    listed = attendees if isinstance(attendees, list) else []
    body = to_remote(item.draft, listed)
    body.setdefault("recurrence", [])
    master = await _patch(client, cal, item.remote_id, _whole_times(body), group.master)
    held = {str(e["id"]): e for e in group.exceptions}
    await _exceptions(client, cal, item.draft, item.remote_id, held)
    return Group(master, tuple(held.values()))


async def _answer(client: GoogleClient, cal: str, item: OutItem, etag: str | None) -> Group:
    group = await _current(client, cal, item.remote_id, etag)
    master = group.master
    asked = response_out(master, item.draft.content.own)
    if asked is not None:
        master = await _patch(client, cal, item.remote_id, asked, master)
    held = {str(e["id"]): e for e in group.exceptions}
    for override in item.draft.overrides:
        made = instance_of(item.remote_id, item.draft.series, override.recurrence_id)
        exception = held.get(made)
        asked = response_out(exception, override.content.own) if exception else None
        if exception is not None and asked is not None:
            await _patch_instance(client, cal, made, asked, held)
    return Group(master, tuple(held.values()))


async def _insert(client: GoogleClient, cal: str, item: OutItem) -> Group:
    body = to_remote(item.draft, ()) | {"id": item.remote_id}
    reply = await client.send("POST", events_path(cal), query=SEND, body=body, allow=(409,))
    if reply.status == 409:  # the id is held: deleted for good, or our own lost attempt
        group = await read_group(client, cal, item.remote_id)
        if group is None or cancelled(group.master):
            raise RemoteIdGone()
        return await _update(client, cal, item, group)
    held: dict[str, Json] = {}
    await _exceptions(client, cal, item.draft, item.remote_id, held)
    return Group(reply.data or {"id": item.remote_id}, tuple(held.values()))


async def put(client: GoogleClient, link: LinkState, item: OutItem, etag: str | None) -> Stored:
    cal = link.remote_id
    if not item.organiser_is_self:
        group = await _answer(client, cal, item, etag)
    elif etag is None:
        group = await _insert(client, cal, item)
    else:
        group = await _update(client, cal, item, await _current(client, cal, item.remote_id, etag))
    return Stored(item.remote_id, group_etag(group))


async def delete(client: GoogleClient, link: LinkState, remote_id: str, etag: str | None) -> None:
    cal = link.remote_id
    held: Json | None = None
    if etag is not None:
        group = await read_group(client, cal, remote_id)
        if group is None or cancelled(group.master):
            return
        if group_etag(group) != etag:
            raise PreconditionFailed()
        held = group.master
    master_etag = held.get("etag") if held is not None else None
    await client.send(
        "DELETE",
        event_path(cal, remote_id),
        query=SEND,
        if_match=master_etag if isinstance(master_etag, str) else None,
        allow=(404, 410),
    )
