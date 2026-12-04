"""Writing to a CalDAV calendar (plan M10 task 15, decision 14; RFC 4791 5.3.2).

- The file is named after the remote id the engine formed before the first send (our
  event's id and generation, `hrefs.file_name`), never after the UID (a UID is not safe
  as a file name).
- `put` without an ETag creates: `If-None-Match: *`. When that is refused (412), the
  object is our own from an attempt whose answer was lost (I13): its ETag is read and
  it is written over with `If-Match`, so nothing is made twice. A mirror copy's is
  read first (review M10b-B-1, re-check RC-M10b-2): a member carrying this account's
  mark (`X-HERD-COPY`) is our own copy (a lost answer, or one kept while its deletion
  waited) and is written over with its ETag; any other is `Refused`
  (`remote_ids.ID_TAKEN`). With an ETag:
  `If-Match`, and 412 is `PreconditionFailed` (the engine's conflict path), as is a
  404 or 410 (the member went meanwhile, review R15-10: the engine forgets the ETag and
  the token and reads anew; the round never fails for good).
- A server that refuses the UID because another member holds it
  (`CALDAV:no-uid-conflict`, 403 or 409, naming that member) gets our state written
  over that member with its ETag, which then is the event's remote object (its remote
  id goes back in `Stored`): the existing resource is linked, never doubled. Never for
  a mirror copy (`OutItem.copy`, task 16, review R16-6): that member is her own object
  (an invitation that came by mail, an event of the calendar), so the copy is
  `Refused` (`UID_TAKEN`) and given up for the round.
- A PUT answered without an ETag (a server that stores the object in its own form must
  not give one; iCloud and some Nextcloud apps never do) is followed by reading the
  member's ETag (PROPFIND `getetag`), so the next read finds it unchanged. An ETag
  from XML follows the header's rule (`client.etag_value`, R15-7); another is none.
- `delete` sends `If-Match` when it has an ETag (412, 404 and 410 `PreconditionFailed`,
  R15-10); without one a member already gone (404, 410) is no failure.
- What goes (review M10b-B-2, `merge.py`): over an object we read, our modelled state
  merged into its text as last read (`OutItem.base_text`; a link kept without one reads
  the member once, `If-Match` its ETag: another ETag is `PreconditionFailed`), so
  nothing we do not model is taken away there; a text we cannot take apart is
  `Refused` (`UNMERGEABLE`), as is one beyond the merge's own bounds (8 MiB, 100,000
  lines, `merge_lines.py`; re-check RC2-M10b-1): nothing is sent for the round. The
  merge runs in a thread, never on the event loop. A copy is written whole with its
  mark (`X-HERD-COPY`, review M10b-B-1). Where she does not organise it or the read
  was lossy, only TRANSP is ours (re-check RC-M10b-1). Every ATTENDEE line we add
  carries `SCHEDULE-AGENT=CLIENT`; the server's stay as they were. The text written
  comes back as `Stored.text` (≤ 256 KiB; never a copy's).
- XML answers are read in a thread (`caldav_xml.read_multistatus`, `read_error`).
"""

import asyncio
from dataclasses import replace
from datetime import datetime

from app.modules.calendars.sync.caldav import hrefs, merge, resources
from app.modules.calendars.sync.caldav.client import DavClient, check, etag_value
from app.modules.calendars.sync.caldav_xml import (
    CALDAV,
    DAV,
    XmlRefused,
    propfind,
    read_error,
    read_multistatus,
)
from app.modules.calendars.sync.provider import (
    LinkState,
    OutItem,
    PreconditionFailed,
    Refused,
    Stored,
    Unavailable,
)
from app.modules.calendars.sync.remote_ids import ID_TAKEN

_ETAG = propfind([(DAV, "getetag")])
GONE = frozenset({404, 410})
UID_TAKEN = "calendar_sync.copy_uid_taken"  # a copy's UID held by another member
UNMERGEABLE = "calendar_sync.resource_unmergeable"  # a text we cannot write into


def _url(link: LinkState, client: DavClient, remote_id: str) -> str:
    if not hrefs.within(link.remote_id, client.origins):
        raise Unavailable("calendar_sync.href_outside")
    return link.remote_id + hrefs.file_name(remote_id)


async def etag_of(client: DavClient, url: str) -> str | None:
    """The member's ETag now (None when it is gone)."""
    answer = await client.request("PROPFIND", url, body=_ETAG, depth="0")
    if answer.status in GONE:
        return None
    try:
        found = await read_multistatus(check(answer, 207).body)
    except XmlRefused as refused:
        raise Unavailable(refused.code) from None
    raw = next((r.text(DAV, "getetag") for r in found.responses if r.text(DAV, "getetag")), None)
    return etag_value(raw) if raw else None


async def _uid_holder(body: bytes, link: LinkState) -> str | None:
    found = await read_error(body)
    conflict = found.find(CALDAV, "no-uid-conflict") if found is not None else None
    href = conflict.find(DAV, "href") if conflict is not None else None
    if href is None or not href.text:
        return None
    try:
        return hrefs.remote_id(hrefs.member(link.remote_id, href.text))
    except hrefs.NotAMember:
        return None


async def put(
    client: DavClient,
    link: LinkState,
    item: OutItem,
    *,
    etag: str | None,
    now: datetime,
    again: bool = True,
) -> Stored:
    url = _url(link, client, item.remote_id)
    headers = {"Content-Type": resources.MEDIA_TYPE}
    if etag is None:
        headers["If-None-Match"] = "*"
    else:
        headers["If-Match"] = etag
    body = await _body(client, url, item, etag, now)
    answer = await client.request("PUT", url, body=body, headers=headers)
    if etag is not None and answer.status in GONE:
        raise PreconditionFailed()
    if answer.status == 412:
        if etag is None and item.copy:
            held = await _own_copy(client, url, item.owner) if again else None
            if held is None:
                raise Refused(ID_TAKEN)  # another's object (or gone meanwhile: next round)
            return await put(client, link, item, etag=held, now=now, again=False)
        held = await etag_of(client, url) if etag is None and again else None
        if held is None:
            raise PreconditionFailed()
        return await put(client, link, item, etag=held, now=now, again=False)
    if answer.status in (403, 409) and again:
        holder = await _uid_holder(answer.body, link)
        if holder is not None and holder != item.remote_id:
            if item.copy:
                raise Refused(UID_TAKEN)
            held = await etag_of(client, _url(link, client, holder))
            if held is None:
                raise PreconditionFailed()
            moved = replace(item, remote_id=holder)
            return await put(client, link, moved, etag=held, now=now, again=False)
    check(answer, 200, 201, 204)
    kept = body.decode() if len(body) <= merge.MAX_BASE_BYTES and not item.copy else None
    return Stored(item.remote_id, answer.etag or await etag_of(client, url), text=kept)


async def _body(
    client: DavClient, url: str, item: OutItem, etag: str | None, now: datetime
) -> bytes:
    """What goes (review M10b-B-2): a copy whole with its mark; over a known object
    our state merged into its text as read (fetched once when none was kept)."""
    ours = resources.to_ics(item.draft, now=now)
    base = item.base_text
    if base is None and etag is not None and not item.copy:
        base = await _current(client, url, etag)
    try:  # in a thread: linear, bounded, but never on the event loop (RC2-M10b-1)
        if item.copy:
            return await asyncio.to_thread(merge.whole, ours, mark=item.owner)
        if base is None:
            return await asyncio.to_thread(merge.whole, ours)
        return await asyncio.to_thread(merge.merged, base, ours, own=item.organiser_is_self)
    except (merge.Unmergeable, UnicodeDecodeError):
        raise Refused(UNMERGEABLE) from None


async def _own_copy(client: DavClient, url: str, owner: str | None) -> str | None:
    """The ETag of the member under a copy's id when it carries this account's mark
    (re-check RC-M10b-2: our own copy, kept at the server while its deletion waited or
    made by an attempt whose answer was lost), else None."""
    answer = await client.request("GET", url)
    if answer.status in GONE:
        return None
    check(answer, 200)
    if owner is None or merge.copy_mark(answer.body) != owner:
        return None
    return answer.etag or await etag_of(client, url)


async def _current(client: DavClient, url: str, etag: str) -> str:
    """The member's text now, when it is still the state `etag` names (a link kept
    before its text was: read once)."""
    answer = await client.request("GET", url)
    if answer.status in GONE:
        raise PreconditionFailed()
    check(answer, 200)
    if answer.etag is not None and answer.etag != etag:
        raise PreconditionFailed()
    try:
        return answer.body.decode()
    except UnicodeDecodeError:
        raise Refused(UNMERGEABLE) from None


async def delete(client: DavClient, link: LinkState, remote_id: str, *, etag: str | None) -> None:
    url = _url(link, client, remote_id)
    answer = await client.request("DELETE", url, headers={"If-Match": etag} if etag else {})
    if answer.status == 412 or (etag and answer.status in GONE):
        raise PreconditionFailed()
    if answer.status in GONE:
        return
    check(answer, 200, 204)
