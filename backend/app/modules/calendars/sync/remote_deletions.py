"""A round deletes the remote objects of copies whose event links went (plan M10 task
16, review R16-1; `remote_deletion_models.py`): at its start (before anything could
make an object under a remote id still to delete) and once its links are done (what
its own push kept). Each deletion is sent with no transaction open, `If-Match` the
last ETag where one is known (a refused precondition: the copy changed there, the
deletion stands, sent without), a 404/410 is done (the provider says so); one the
provider refuses for this object (`Refused`) is given up and counted; then the row
goes in a transaction of its own. Any other failure ends the round as any provider's
failure does, and the rows wait for the next. At most `BATCH` a round; more:
`Round.more`."""

from app.modules.calendars.sync.context import Round
from app.modules.calendars.sync.provider import LinkState, PreconditionFailed, Refused
from app.modules.calendars.sync.remote_deletion_repository import RemoteDeletionRepository

BATCH = 100
DELETED = "copy_withdrawn"
REFUSED = "copy_withdrawal_refused"


async def work_off(r: Round) -> None:
    async with r.write() as session:
        rows = await RemoteDeletionRepository(session, r.org_id).of_account(r.account_id, BATCH)
        held = [(row.id, row.calendar_remote_id, row.remote_id, row.etag) for row in rows]
    for row_id, calendar, remote_id, etag in held:
        state = LinkState(calendar, None, "UTC", r.identity)
        try:
            try:
                await r.call(r.provider.delete(r.access, state, remote_id, etag=etag))
            except PreconditionFailed:
                await r.call(r.provider.delete(r.access, state, remote_id, etag=None))
            r.counts[DELETED] += 1
        except Refused as refused:
            r.counts[REFUSED] += 1
            r.counts[refused.code] += 1
        async with r.write() as session:
            await RemoteDeletionRepository(session, r.org_id).forget([row_id])
    r.more = r.more or len(held) >= BATCH
