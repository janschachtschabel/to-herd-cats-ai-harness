"""A round deletes the remote objects of copies whose event links went (plan M10 task
16, review R16-1; `remote_deletion_models.py`): at its start (before anything could
make an object under a remote id still to delete) and once its links are done (what
its own push kept). Each deletion is sent with no transaction open, `If-Match` the
last ETag where one is known (a refused precondition: the copy changed there, the
deletion stands, sent without), a 404/410 is done (the provider says so); then the row
goes in a transaction of its own. At most `BATCH` a round; more: `Round.more`.

Failures never fail the round or keep its links from being read (re-check RC16-3):
one the provider refuses for this object (`Refused`, or a CalDAV 403, 405 or 423,
`REFUSED_STATUSES`) gives the row up, counted `REFUSED`; a transient one (`Unavailable`,
`Throttled`, a timeout) leaves this and the remaining rows for the next round, counted
`WAITING` (`Round.deletions_waiting`: they do not make the account due at once).
Only a failure of the account itself (`NotAuthorized`, `TokenExpired`) ends the round."""

from app.modules.calendars.sync.context import Round
from app.modules.calendars.sync.provider import (
    LinkState,
    PreconditionFailed,
    Refused,
    Throttled,
    Unavailable,
)
from app.modules.calendars.sync.remote_deletion_repository import RemoteDeletionRepository

BATCH = 100
DELETED = "copy_withdrawn"
REFUSED = "remote_deletion_refused"
WAITING = "remote_deletion_waiting"
REFUSED_STATUSES = frozenset(f"calendar_sync.http_{n}" for n in (403, 405, 423))


async def work_off(r: Round) -> None:
    if r.deletions_waiting:
        return  # the provider could not take one this round
    async with r.write() as session:
        rows = await RemoteDeletionRepository(session, r.org_id).of_account(r.account_id, BATCH)
        held = [(row.id, row.calendar_remote_id, row.remote_id, row.etag) for row in rows]
    for row_id, calendar, remote_id, etag in held:
        state = LinkState(calendar, None, "UTC", r.identity)
        try:
            await _delete(r, state, remote_id, etag)
            r.counts[DELETED] += 1
        except Refused as refused:
            r.counts[REFUSED] += 1
            r.counts[refused.code] += 1
        except (Unavailable, Throttled) as failure:
            if failure.code not in REFUSED_STATUSES:
                r.counts[WAITING] += 1
                r.deletions_waiting = True
                return
            r.counts[REFUSED] += 1
            r.counts[failure.code] += 1
        async with r.write() as session:
            await RemoteDeletionRepository(session, r.org_id).forget([row_id])
    r.more = r.more or len(held) >= BATCH


async def _delete(r: Round, state: LinkState, remote_id: str, etag: str | None) -> None:
    try:
        await r.call(r.provider.delete(r.access, state, remote_id, etag=etag))
    except PreconditionFailed:
        await r.call(r.provider.delete(r.access, state, remote_id, etag=None))
