"""Before an account is disconnected its copies are deleted at the provider, while its
access still works (plan M10 task 16, decision 15, review R16-5): the copies made here
in its links and the remote deletions it still holds (`remote_deletion_models.py`), at
most `AT_ONCE`, all within `PROVIDER_CALL_SECONDS`, and only when the person's
`remote_limit.REMOTE_LIMIT` admits one more ask (it counts as one). The provider is
asked with no transaction or pooled connection held (`between`, the router's commit),
each deletion `If-Match` its ETag where one is known (a refused precondition: sent
without), a 404/410 done, one the provider refuses passed over.

The account goes now whatever happens: what is not deleted then (a failure, the time,
the limit, more than `AT_ONCE`, a provider this installation does not serve) stays at
the provider, with its access gone (`docs/KALENDER.md`)."""

import asyncio
from collections.abc import Awaitable, Callable

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.actor import Actor
from app.modules.calendars.sync import remote_limit
from app.modules.calendars.sync.access import access_of
from app.modules.calendars.sync.context import PROVIDER_CALL_SECONDS
from app.modules.calendars.sync.models import CalendarAccount
from app.modules.calendars.sync.provider import (
    LinkState,
    PreconditionFailed,
    Refused,
    SyncError,
    SyncProvider,
)
from app.modules.calendars.sync.remote_deletion_repository import RemoteDeletionRepository
from app.modules.connectors.models import Connector

AT_ONCE = 50


async def delete_copies_first(
    session: AsyncSession,
    actor: Actor,
    account: CalendarAccount,
    connector: Connector | None,
    provider: SyncProvider | None,
    between: Callable[[], Awaitable[None]],
) -> int:
    """The number of copies deleted at the provider."""
    held = await RemoteDeletionRepository(session, actor.org_id).held_by(account.id, AT_ONCE)
    if not held or provider is None or connector is None:
        return 0
    if not await remote_limit.admit(session, actor):
        return 0
    await between()  # nothing held while the provider answers (commits the ask)
    deleted = 0
    try:
        access = await access_of(account, connector)
        async with asyncio.timeout(PROVIDER_CALL_SECONDS):
            for calendar, remote_id, etag in held:
                state = LinkState(calendar, None, "UTC")
                try:
                    try:
                        await provider.delete(access, state, remote_id, etag=etag)
                    except PreconditionFailed:
                        await provider.delete(access, state, remote_id, etag=None)
                except Refused:
                    continue
                deleted += 1
    except (TimeoutError, SyncError):
        pass  # the rest stays at the provider
    return deleted
