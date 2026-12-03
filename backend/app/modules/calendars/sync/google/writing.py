"""Writing to a Google calendar (plan M10 task 14, decisions 14 and 15, I12, I13).

- `put` with no ETag inserts the event under our own id (`ids.event_id`, sent as
  `id`; Google keeps its own `iCalUID`, ours goes as `herdUid`). A 409 means the id is
  held: deleted (`cancelled`, Google never takes it again) is `RemoteIdGone`, live it
  is our own earlier attempt (a lost worker) and is updated, never made twice, but only
  when it is ours: a mirror copy carries its account's mark
  (`extendedProperties.private.herdCopy`, `remote_ids.owner_mark`), and an object whose
  mark is not the one we send (another person's copy, or a copy where an event of ours
  goes) is `Refused` (`ID_TAKEN`, review M10b-B-1), never written over.
- `put` with an ETag reads the object (`groups.read_group`) and compares its group
  ETag (`mapping.group_etag`): another one, or the object gone, is
  `PreconditionFailed`; then the master is sent `PATCH` with `If-Match` its own ETag
  (412: `PreconditionFailed`). Times are sent whole (the other form of a time
  cleared), the recurrence always (empty for a single event).
- The occurrences: only what differs from Google's exceptions (`plan.exceptions`,
  review R14-6), each `If-Match` its exception's ETag; an instance Google does not
  have (404) is left and named in `Stored.left` (`INSTANCE_MISSING`, R14-13).
- One put stays within the client's requests and time (`client.MAX_REQUESTS`,
  `CALL_SECONDS`): what does not fit is left for the next put (`Stored.complete`
  False, review R14-1/R14-11), which reads the group again and plans the rest.
- A cancelled event (the series itself) is withdrawn (review R14-2): Google shows no
  cancelled event, so its object is deleted there (`If-Match` as above; an event never
  sent is not sent at all) and `Stored.withdrawn` says so; the engine keeps the event
  here cancelled and makes it anew under the next generation id if it takes place
  again.
- Held events: one organised elsewhere (`organiser_is_self` false, I12), or one whose
  read leaves something out (`mapping.lossy`, judged on Google's state at each put,
  review R14-3): only her answer and her `busy` go (`mapping_out.held_out`), on the
  master and each override that Google holds; nothing else is sent, so nothing a read
  cut is ever taken away there.
- Every write that touches attendee matters asks Google to tell the attendees
  (`sendUpdates=all`, decision 15: the addresses alone ever reach Google); `busy`
  alone goes with `sendUpdates=none`. The ETag returned is the group's after the
  writes, from Google's answers.
- `delete` with an ETag compares it as `put` does; a deleted or unknown object is no
  failure.
"""

from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any

from app.modules.calendars.ical.drafts import EventDraft, Status
from app.modules.calendars.sync.google.client import GoogleClient
from app.modules.calendars.sync.google.groups import event_path, events_path, read_group
from app.modules.calendars.sync.google.mapping import (
    COPY_KEY,
    Group,
    Json,
    cancelled,
    group_etag,
    lossy,
)
from app.modules.calendars.sync.google.mapping_out import held_out, instance_of, to_remote
from app.modules.calendars.sync.google.plan import CANCEL_COST, Cancel, Patch, exceptions
from app.modules.calendars.sync.provider import (
    LinkState,
    OutItem,
    PreconditionFailed,
    Refused,
    RemoteIdGone,
    Stored,
)
from app.modules.calendars.sync.remote_ids import ID_TAKEN

SEND = {"sendUpdates": "all"}
QUIET = {"sendUpdates": "none"}
INSTANCE_MISSING = "calendar_sync.instance_missing"
MARGIN_SECONDS = 10.0  # no write begins with less of the call's time left
_TIMES = ("date", "dateTime", "timeZone")


@dataclass
class Held:
    """The group as the writes leave it."""

    master: Json
    exceptions: dict[str, Json]
    complete: bool = True
    left: list[str] = field(default_factory=list)

    def group(self) -> Group:
        return Group(self.master, tuple(self.exceptions.values()))


def _whole_times(body: dict[str, Any]) -> dict[str, Any]:
    """`start`/`end` with the other form cleared (a PATCH merges nested objects)."""
    for key in ("start", "end"):
        if key in body:
            body[key] = {name: None for name in _TIMES} | body[key]
    return body


def _room(client: GoogleClient, cost: int = 1) -> bool:
    return client.left >= cost and client.time_left() > MARGIN_SECONDS


def _etag(event: Json | None) -> str | None:
    found = event.get("etag") if event is not None else None
    return found if isinstance(found, str) else None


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
    query = QUIET if set(body) == {"transparency"} else SEND
    path = event_path(cal, event_id)
    reply = await client.send("PATCH", path, query=query, body=body, if_match=_etag(held))
    return reply.data or {"id": event_id}


async def _patch_instance(
    client: GoogleClient, cal: str, step: Patch, held: Held, *, whole: bool = True
) -> None:
    """An instance's answer into `held`; one Google has no instance for (404) is left."""
    body = _whole_times(step.body) if whole else step.body
    query = QUIET if set(body) == {"transparency"} else SEND
    exception = held.exceptions.get(step.id)
    reply = await client.send(
        "PATCH",
        event_path(cal, step.id),
        query=query,
        body=body,
        if_match=_etag(exception),
        allow=(404,),
    )
    if reply.status == 404:
        held.left.append(INSTANCE_MISSING)
    else:
        held.exceptions[step.id] = reply.data or {"id": step.id}


async def _cancel(client: GoogleClient, cal: str, exception: Json, held: Held) -> None:
    path = event_path(cal, str(exception["id"]))
    query, etag = SEND, _etag(exception)
    await client.send("DELETE", path, query=query, if_match=etag, allow=(404, 410))
    reply = await client.send("GET", path, allow=(404, 410))
    held.exceptions[str(exception["id"])] = reply.data or {**exception, "status": "cancelled"}


async def _occurrences(
    client: GoogleClient, cal: str, link: LinkState, draft: EventDraft, rid: str, held: Held
) -> None:
    if draft.series.rrule is None and not draft.series.rdates:
        held.exceptions.clear()  # Google drops a series' exceptions with its recurrence
        return
    for step in exceptions(draft, rid, held.exceptions, link.time_zone, link.identity):
        if not _room(client, CANCEL_COST if isinstance(step, Cancel) else 1):
            held.complete = False
            return
        if isinstance(step, Cancel):
            await _cancel(client, cal, step.exception, held)
        else:
            await _patch_instance(client, cal, step, held)


def _body(item: OutItem, listed: Any, identity: str | None) -> dict[str, Any]:
    body = to_remote(item.draft, listed, identity)
    if item.owner is not None:
        body["extendedProperties"]["private"][COPY_KEY] = item.owner
    return body


def _owner(master: Json) -> str | None:
    extended = master.get("extendedProperties")
    private = extended.get("private") if isinstance(extended, Mapping) else None
    owner = private.get(COPY_KEY) if isinstance(private, Mapping) else None
    return owner if isinstance(owner, str) else None


async def _update(client: GoogleClient, link: LinkState, item: OutItem, group: Group) -> Held:
    cal = link.remote_id
    attendees = group.master.get("attendees")
    listed = attendees if isinstance(attendees, list) else []
    body = _body(item, listed, link.identity)
    body.setdefault("recurrence", [])
    master = await _patch(client, cal, item.remote_id, _whole_times(body), group.master)
    held = Held(master, {str(e["id"]): e for e in group.exceptions})
    await _occurrences(client, cal, link, item.draft, item.remote_id, held)
    return held


async def _held_back(client: GoogleClient, link: LinkState, item: OutItem, group: Group) -> Held:
    """Only her answer and `busy` (an event organised elsewhere, or read lossily)."""
    cal, draft = link.remote_id, item.draft
    held = Held(group.master, {str(e["id"]): e for e in group.exceptions})
    asked = held_out(group.master, draft.content, link.identity)
    if asked is not None:
        held.master = await _patch(client, cal, item.remote_id, asked, group.master)
    for override in draft.overrides:
        made = instance_of(item.remote_id, draft.series, override.recurrence_id)
        exception = held.exceptions.get(made)
        asked = held_out(exception, override.content, link.identity) if exception else None
        if asked is None:
            continue
        if not _room(client):
            held.complete = False
            break
        await _patch_instance(client, cal, Patch(made, asked), held, whole=False)
    return held


async def _insert(client: GoogleClient, link: LinkState, item: OutItem) -> Held:
    cal = link.remote_id
    body = _body(item, (), link.identity) | {"id": item.remote_id}
    reply = await client.send("POST", events_path(cal), query=SEND, body=body, allow=(409,))
    if reply.status == 409:  # the id is held: deleted for good, or our own lost attempt
        group = await read_group(client, cal, item.remote_id)
        if group is None or cancelled(group.master):
            raise RemoteIdGone()
        if _owner(group.master) != item.owner:
            raise Refused(ID_TAKEN)  # not our own attempt (M10b-B-1)
        return await _update(client, link, item, group)
    held = Held(reply.data or {"id": item.remote_id}, {})
    await _occurrences(client, cal, link, item.draft, item.remote_id, held)
    return held


async def _withdraw(
    client: GoogleClient, link: LinkState, item: OutItem, etag: str | None
) -> Stored:
    if etag is not None:
        await delete(client, link, item.remote_id, etag)
    return Stored(item.remote_id, None, withdrawn=True)


async def put(client: GoogleClient, link: LinkState, item: OutItem, etag: str | None) -> Stored:
    cal = link.remote_id
    if item.organiser_is_self and item.draft.content.status is Status.CANCELLED:
        return await _withdraw(client, link, item, etag)
    if etag is None and item.organiser_is_self:
        held = await _insert(client, link, item)
    else:
        group = await _current(client, cal, item.remote_id, etag)
        mine = item.organiser_is_self and not lossy(group, link.time_zone, link.identity)
        held = await (_update if mine else _held_back)(client, link, item, group)
    stored = group_etag(held.group())
    return Stored(item.remote_id, stored, complete=held.complete, left=tuple(held.left))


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
    await client.send(
        "DELETE",
        event_path(cal, remote_id),
        query=SEND,
        if_match=_etag(held),
        allow=(404, 410),
    )
