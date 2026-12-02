"""What a fetch leaves on its subscription (plan M10 decision 11, task 8b), written in
the fetch loop's transaction after the fetch, with the row locked.

- Only the worker whose lease is still the row's writes anything (`held`): one that
  outlived its lease (another took the row over) writes nothing. A subscription
  changed meanwhile by its moderators (a new address, paused, fetched now: its
  `version` rose) takes no result of the fetch made before; its lease is let go.
- `succeeded`: failures forgotten, due again `HERD_CALENDAR_SUBSCRIPTION_MINUTES`
  later, the ETag kept for `If-None-Match`.
- `failed`: the code kept (never text of the answer), failures counted, due again
  after a backoff (`BACKOFF` doubling, at most the interval); the fifth failure in a
  row pauses it (`version` rises) and tells the moderators of its space (reason
  `calendar_paused`, the activity view; live through `notification.created`).
"""

import uuid
from datetime import datetime, timedelta
from enum import StrEnum

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.outbox import EventActor
from app.core.principal import Principal
from app.modules.calendars.subscription_models import MAX_FAILURES, CalendarSubscription
from app.modules.calendars.subscription_repository import FetchRepository, SubscriptionRepository
from app.modules.messaging.notifications import announce_as

BACKOFF = timedelta(minutes=5)


class Held(StrEnum):
    OURS = "ours"  # the lease and the version the fetch began with
    CHANGED = "changed"  # changed meanwhile: lease let go, nothing else written
    LOST = "lost"  # no longer leased to this worker (or gone): nothing written


async def held(
    session: AsyncSession, subscription_id: uuid.UUID, until: datetime, version: int
) -> tuple[Held, CalendarSubscription | None]:
    row = await FetchRepository(session).lock(subscription_id)
    if row is None or row.leased_until != until:
        return Held.LOST, None
    if row.version != version:
        row.leased_until = None
        await session.flush()
        return Held.CHANGED, row
    return Held.OURS, row


async def let_go(session: AsyncSession, subscription_id: uuid.UUID, until: datetime) -> None:
    """The lease given back, nothing else written, when the claimed row is not fetched
    (`to_fetch` refused it: changed since the claim or paused; re-check M10a, nit B-3),
    so a moderator's new address or "fetch now" waits for no lease to run out."""
    row = await FetchRepository(session).lock(subscription_id)
    if row is not None and row.leased_until == until:
        row.leased_until = None
        await session.flush()


def succeeded(
    row: CalendarSubscription,
    now: datetime,
    interval: timedelta,
    etag: str | None,
    digest: bytes | None,
) -> None:
    """A fetch that worked: due again after `interval`; the ETag and the body's digest
    kept only for a file written whole (None otherwise)."""
    row.etag = etag
    row.body_sha256 = digest
    row.fetched_at = now
    row.failures = 0
    row.last_code = None
    row.next_fetch_at = now + interval
    row.leased_until = None


def released(row: CalendarSubscription, now: datetime) -> None:
    """Let go without an outcome (the process's import slots were full): due again."""
    row.leased_until = None
    row.next_fetch_at = now + timedelta(minutes=1)


async def failed(
    session: AsyncSession,
    row: CalendarSubscription,
    code: str,
    now: datetime,
    interval: timedelta,
) -> bool:
    """Whether this failure paused it."""
    row.failures += 1
    row.last_code = code
    row.leased_until = None
    row.next_fetch_at = now + min(BACKOFF * 2 ** (row.failures - 1), interval)
    if row.failures < MAX_FAILURES:
        await session.flush()
        return False
    row.paused_at = now
    row.version += 1
    await session.flush()
    repo = SubscriptionRepository(session, row.org_id)
    told = await repo.tell_paused(row.id, await repo.moderators(row.space_id))
    acting = EventActor(row.org_id, Principal.system())
    for notification in told:
        await announce_as(session, acting, None, notification)
    return True
