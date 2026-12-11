"""Before an account is disconnected its copies are deleted at the provider, while its
access still works (plan M10 task 16, decision 15, review R16-5, re-check RC16-1).

- `withdraw_copies`, in the transaction `between()` commits: the copy target cleared
  (audited `calendar.copy_target_set`), every link's copies let go
  (`withdrawal.let_go`: our remote objects kept in `calendar_remote_deletion`, the
  copies' event links gone) and the account `changing.changed` (a running round
  writes nothing more), in the lock order connector → account → link → event link.
  So nothing is sent while a copy's event link still stands: should the disconnect
  break off after the deletions, the account's next round works the kept rows off
  and never reads a copy as deleted by her (no decline).
- `delete_copies_first`: at most `AT_ONCE` kept rows, all within
  `PROVIDER_CALL_SECONDS` (the access, an OAuth renewal included, too: RC16-4), and
  only when the person's `remote_limit.REMOTE_LIMIT` admits one more ask (it counts
  as one). The provider is asked with no transaction or pooled connection held
  (`between`, the router's commit), each deletion `If-Match` its ETag where one is
  known (a refused precondition: sent without), a 404/410 done; each row sent, or
  refused for its object (`remote_deletions.REFUSED_STATUSES` too), is forgotten.

The account goes now whatever happens: what is not deleted then (a failure, the time,
the limit, more than `AT_ONCE`, a provider this installation does not serve) stays at
the provider, with its access gone (`docs/KALENDER.md`)."""

import uuid
from collections.abc import Awaitable, Callable, Sequence
from datetime import datetime

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.actor import Actor
from app.modules.audit.recorder import record
from app.modules.calendars.sync import remote_deletions, remote_limit
from app.modules.calendars.sync.access import access_of
from app.modules.calendars.sync.changing import changed
from app.modules.calendars.sync.context import PROVIDER_CALL_SECONDS, asking
from app.modules.calendars.sync.models import CalendarAccount
from app.modules.calendars.sync.provider import (
    LinkState,
    NotAuthorized,
    PreconditionFailed,
    SyncError,
    SyncProvider,
    TokenExpired,
)
from app.modules.calendars.sync.remote_deletion_repository import RemoteDeletionRepository
from app.modules.calendars.sync.withdrawal import TARGET_SET, let_go
from app.modules.connectors.models import Connector

AT_ONCE = 50


async def withdraw_copies(
    session: AsyncSession,
    actor: Actor,
    account: CalendarAccount,
    link_ids: Sequence[uuid.UUID],
    now: datetime,
) -> None:
    """The account (locked after its connector) gives up its copies before anything is
    sent."""
    if account.copy_link_id is not None:
        account.copy_link_id = None
        details = {"link_id": None}
        await record(session, actor, TARGET_SET, "calendar_account", account.id, details)
    for link_id in link_ids:
        await let_go(session, actor.org_id, link_id)
    changed(account, now)
    await session.flush()


async def delete_copies_first(
    session: AsyncSession,
    actor: Actor,
    account: CalendarAccount,
    connector: Connector | None,
    provider: SyncProvider | None,
    between: Callable[[], Awaitable[None]],
) -> int:
    """The number of copies deleted at the provider (`withdraw_copies` ran first)."""
    repo = RemoteDeletionRepository(session, actor.org_id)
    rows = await repo.of_account(account.id, AT_ONCE)
    held = [(row.id, row.calendar_remote_id, row.remote_id, row.etag) for row in rows]
    if not held or provider is None or connector is None:
        return 0
    if not await remote_limit.admit(session, actor):
        return 0
    await between()  # the withdrawal and the ask committed; nothing held from here
    done: list[uuid.UUID] = []
    deleted = 0
    try:
        async with asking(PROVIDER_CALL_SECONDS):
            access = await access_of(account, connector)
            for row_id, calendar, remote_id, etag in held:
                state = LinkState(calendar, None, "UTC")
                try:
                    try:
                        await provider.delete(access, state, remote_id, etag=etag)
                    except PreconditionFailed:
                        await provider.delete(access, state, remote_id, etag=None)
                    deleted += 1
                except (NotAuthorized, TokenExpired):
                    raise
                except SyncError as failure:
                    if not remote_deletions.for_object(failure):
                        raise  # the rest stays kept
                    # given up for this object
                done.append(row_id)
    except (TimeoutError, SyncError):
        pass  # the rest stays kept; with the account it stays at the provider
    if done:
        await repo.forget(done)
    return deleted
