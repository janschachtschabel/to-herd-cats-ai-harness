"""Writing to a CalDAV calendar (plan M10 task 15, decision 14; RFC 4791 5.3.2).

- The file is named after the remote id the engine formed before the first send (our
  event's id and generation, `hrefs.file_name`), never after the UID (a UID is not safe
  as a file name).
- `put` without an ETag creates: `If-None-Match: *`. When that is refused (412), the
  object is our own from an attempt whose answer was lost (I13): its ETag is read and
  it is written over with `If-Match`, so nothing is made twice. With an ETag:
  `If-Match`, and 412 is `PreconditionFailed` (the engine's conflict path).
- A server that refuses the UID because another member holds it
  (`CALDAV:no-uid-conflict`, 403 or 409, naming that member) gets our state written
  over that member with its ETag, which then is the event's remote object (its remote
  id goes back in `Stored`): the existing resource is linked, never doubled.
- A PUT answered without an ETag (a server that stores the object in its own form must
  not give one; iCloud and some Nextcloud apps never do) is followed by reading the
  member's ETag (PROPFIND `getetag`), so the next read finds it unchanged.
- `delete` sends `If-Match` when it has an ETag (412 `PreconditionFailed`); a member
  already gone is no failure.
"""

from dataclasses import replace
from datetime import datetime

from app.modules.calendars.sync.caldav import hrefs, resources
from app.modules.calendars.sync.caldav.client import DavClient, check
from app.modules.calendars.sync.caldav_xml import (
    CALDAV,
    DAV,
    XmlRefused,
    error,
    multistatus,
    propfind,
)
from app.modules.calendars.sync.provider import (
    LinkState,
    OutItem,
    PreconditionFailed,
    Stored,
    Unavailable,
)

_ETAG = propfind([(DAV, "getetag")])


def _url(link: LinkState, client: DavClient, remote_id: str) -> str:
    if not hrefs.within(link.remote_id, client.origins):
        raise Unavailable("calendar_sync.href_outside")
    return link.remote_id + hrefs.file_name(remote_id)


async def etag_of(client: DavClient, url: str) -> str | None:
    """The member's ETag now (None when it is gone)."""
    answer = await client.request("PROPFIND", url, body=_ETAG, depth="0")
    if answer.status == 404:
        return None
    try:
        found = multistatus(check(answer, 207).body)
    except XmlRefused as refused:
        raise Unavailable(refused.code) from None
    return next((r.text(DAV, "getetag") for r in found.responses if r.text(DAV, "getetag")), None)


def _uid_holder(body: bytes, link: LinkState) -> str | None:
    found = error(body)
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
    body = resources.to_ics(item.draft, now=now)
    answer = await client.request("PUT", url, body=body, headers=headers)
    if answer.status == 412:
        held = await etag_of(client, url) if etag is None and again else None
        if held is None:
            raise PreconditionFailed()
        return await put(client, link, item, etag=held, now=now, again=False)
    if answer.status in (403, 409) and again:
        holder = _uid_holder(answer.body, link)
        if holder is not None and holder != item.remote_id:
            held = await etag_of(client, _url(link, client, holder))
            if held is None:
                raise PreconditionFailed()
            moved = replace(item, remote_id=holder)
            return await put(client, link, moved, etag=held, now=now, again=False)
    check(answer, 200, 201, 204)
    return Stored(item.remote_id, answer.etag or await etag_of(client, url))


async def delete(client: DavClient, link: LinkState, remote_id: str, *, etag: str | None) -> None:
    url = _url(link, client, remote_id)
    answer = await client.request("DELETE", url, headers={"If-Match": etag} if etag else {})
    if answer.status == 404:
        return
    if answer.status == 412:
        raise PreconditionFailed()
    check(answer, 200, 204)
