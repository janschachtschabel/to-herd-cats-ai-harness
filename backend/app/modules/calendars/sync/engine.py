"""One round of one linked account (plan M10 decisions 12 to 14, task 13b).

`sync_account` reads the account, its links and its connector in a short transaction,
then the person's access (`access.access_of`: an OAuth token about to expire, or
refused by the provider, is renewed) with no transaction open; a provider
that names its account is asked for it first, and another account than the first
round's is `NotAuthorized` (`identity.IDENTITY_CHANGED`, task 14; a digest under a
key no longer known is learned anew and audited, `RELEARNED`, review R14-8), and its
name is handed to the links' reads (`Round.identity`); then, link by
link, reads the remote changes (`pull.pull_link`) and sends the local ones
(`push.push_link`, `two_way` links only, and not for a link that just turned
`too_large` or whose read goes on next round); before the links and after them it
deletes the remote objects of copies whose event links went
(`remote_deletions.work_off`, task 16, review R16-1). A link whose calendar is not a `local`
or `external` calendar of the person's own personal space is neither read nor sent
(`LINK_REFUSED`, review R13b-1). Every page and every send's answer is a transaction
of its own (`Round.write`), no transaction is ever open while the provider is asked,
and each call has its time limit (`Round.call`).

The outcome is kept on the account in a last transaction (`_finish`):
- synced: failures forgotten, due again `HERD_CALENDAR_SYNC_MINUTES` later; at once
  when work was left over, or when something of its links waits to be sent that the
  round did not leave on purpose (marked or made while it ran, review R13b-10);
- `ImportBusy` (the process's import write slot taken, as for subscriptions): due in
  `BUSY_RETRY`, outcome `busy`, not a failure;
- `NotAuthorized` (also a connector without its secret, a refused grant):
  `needs_reconnect`, no longer synced until its person connects again; she is told
  (`telling.tell`, task 13c); a credential not to be had just now is a failure
  (`access.CREDENTIAL_UNAVAILABLE`);
- `Throttled`: due again when the provider said, not counted as a failure;
  `not_before` holds that time and a failure's backoff alike, so a change here
  (`bring_forward`) never asks the provider sooner (review R13b-4);
- any other failure: its code kept (never text), due again after a backoff (`BACKOFF`
  doubling, at most `MAX_BACKOFF`); the fifth in a row (`MAX_FAILURES`) turns it
  `failing` (still synced, at the longest backoff; its person is told, task 13c);
- `Lost` (no longer this worker's, or maintenance began): nothing more is written.

Times come from the `Clock`; nothing of an event's content reaches a log, a metric
or a code.
"""

import logging
import uuid
from collections import Counter
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timedelta

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.clock import Clock
from app.core.config import Settings, get_settings
from app.core.db import Database
from app.modules.audit.recorder import record_system
from app.modules.calendars.import_gate import ImportBusy
from app.modules.calendars.sync import copies, identity, repository
from app.modules.calendars.sync.access import access_of
from app.modules.calendars.sync.context import Lost, Round
from app.modules.calendars.sync.event_link_repository import EventLinkRepository
from app.modules.calendars.sync.models import MAX_FAILURES, AccountState, CalendarAccount
from app.modules.calendars.sync.provider import (
    Access,
    KnowsIdentity,
    NotAuthorized,
    SyncError,
    SyncProvider,
    Throttled,
)
from app.modules.calendars.sync.pull import pull_link
from app.modules.calendars.sync.push import push_link
from app.modules.calendars.sync.remote_deletion_repository import RemoteDeletionRepository
from app.modules.calendars.sync.remote_deletions import work_off
from app.modules.calendars.sync.repository import LinkInfo, SyncRepository
from app.modules.calendars.sync.telling import tell
from app.modules.connectors.models import Connector

logger = logging.getLogger(__name__)

BACKOFF = timedelta(minutes=1)
BUSY_RETRY = timedelta(minutes=1)
LINK_REFUSED = "link_refused"
MAX_BACKOFF = timedelta(hours=1)
ERROR = "calendar_sync.error"  # a failure of our own (logged with its class)
RELEARNED = "calendar.account_identity_relearned"


@dataclass(frozen=True, slots=True)
class Result:
    outcome: str  # `Outcome`
    counts: Counter[str]


class Outcome:
    SYNCED = "synced"
    FAILED = "failed"
    FAILING = "failing"
    NEEDS_RECONNECT = "needs_reconnect"
    THROTTLED = "throttled"
    BUSY = "busy"
    LOST = "lost"


async def _load(
    database: Database, account_id: uuid.UUID
) -> tuple[CalendarAccount, list[LinkInfo], Connector | None] | None:
    async with database.session_factory() as session, session.begin():
        found = await repository.account(session, account_id)
        if found is None:
            return None
        repo = SyncRepository(session, found.org_id)
        links = await repo.links(found.id, found.user_id)
        connector = await repo.connector(found.connector_id)
        session.expunge_all()
        return found, links, connector


async def sync_account(
    database: Database,
    account_id: uuid.UUID,
    provider: SyncProvider,
    clock: Clock,
    *,
    until: datetime | None = None,
    version: int | None = None,
    paused: Callable[[], bool] = lambda: False,
    settings: Callable[[], Settings] = get_settings,
) -> Result:
    """One round of the account: its outcome (`Outcome`) and what it did.
    `until` and `version`: the lease and version it was claimed with (the loop);
    without, it is not checked (a direct call)."""
    loaded = await _load(database, account_id)
    if loaded is None:
        return Result(Outcome.LOST, Counter())
    account, links, connector = loaded
    r = Round(
        database,
        provider,
        Access({}),
        clock,
        account.org_id,
        account.user_id,
        account.id,
        until,
        version,
        paused,
    )
    interval = timedelta(minutes=settings().calendar_sync_minutes)
    try:
        r.access = await access_of(account, connector)
        await _same_account(r, provider, account.provider, settings())
        await work_off(r)  # before anything could make an object under such an id
        for link in links:
            if not link.own:
                r.counts[LINK_REFUSED] += 1
                continue
            if await pull_link(r, link):
                await push_link(r, link)
        await work_off(r)  # what its own push kept
    except Lost:
        return Result(Outcome.LOST, r.counts)
    except ImportBusy:
        due = clock.now() + BUSY_RETRY
        return Result(await _finish(r, Outcome.BUSY, None, due), r.counts)
    except Throttled as throttled:
        due = clock.now() + throttled.retry_after
        return Result(await _finish(r, Outcome.THROTTLED, None, due), r.counts)
    except NotAuthorized as refused:
        return Result(await _finish(r, Outcome.NEEDS_RECONNECT, refused.code, None), r.counts)
    except SyncError as failure:
        return Result(await _finish(r, Outcome.FAILED, failure.code, None), r.counts)
    except Exception as exc:
        logger.warning(
            "calendar.sync_failed",
            extra={"account_id": str(account_id), "error": type(exc).__name__},
        )
        return Result(await _finish(r, Outcome.FAILED, ERROR, None), r.counts)
    due = clock.now() if r.more else clock.now() + interval
    return Result(await _finish(r, Outcome.SYNCED, None, due), r.counts)


async def _same_account(r: Round, provider: SyncProvider, kind: str, settings: Settings) -> None:
    """The access still reaches the account it reached first (`identity.py`), asked
    before anything is read."""
    if not isinstance(provider, KnowsIdentity):
        return
    subject = await r.call(provider.identity(r.access))
    async with r.write() as session:
        row = await repository.account(session, r.account_id, lock=True)
        if row is None:
            raise Lost()
        kept = identity.judged(row.identity_digest, row.identity_key, kind, subject, settings)
        if kept is not None:
            row.identity_digest, row.identity_key = kept.digest, kept.key
            if kept.relearned:  # made under a key no longer known (review R14-8)
                await record_system(session, r.org_id, RELEARNED, "calendar_account", row.id)
    r.identity = subject


async def _finish(r: Round, outcome: str, code: str | None, due: datetime | None) -> str:
    """The outcome kept on the account (`Lost` writes nothing); a round that failed is
    logged once kept, with the ids and its code only (review R21-6)."""
    kept = await _keep(r, outcome, code, due)
    if code is not None and kept != Outcome.LOST:
        logger.warning(
            "calendar.sync_round_failed",
            extra={"account_id": str(r.account_id), "outcome": kept, "code": code},
        )
    return kept


async def _keep(r: Round, outcome: str, code: str | None, due: datetime | None) -> str:
    now = r.clock.now()
    try:
        async with r.write() as session:
            row = await repository.account(session, r.account_id, lock=True)
            if row is None:
                return Outcome.LOST
            row.leased_until = None
            if outcome == Outcome.NEEDS_RECONNECT:
                row.state, row.last_code = AccountState.NEEDS_RECONNECT, code
                row.version += 1
                await tell(session, r.org_id, r.user_id, r.account_id)
                return outcome
            if code is None:  # synced, throttled or busy
                assert due is not None
                if outcome == Outcome.SYNCED:
                    row.failures, row.last_code, row.state = 0, None, AccountState.ACTIVE
                    row.not_before = None
                    if due > now and await _waiting(r, session):
                        due = now
                elif outcome == Outcome.THROTTLED:
                    row.not_before = due
                row.next_sync_at = due
                return outcome
            row.failures += 1
            row.last_code = code
            doublings = min(row.failures - 1, 16)  # past the bound anyway (audit AU6-1)
            row.next_sync_at = now + min(BACKOFF * 2**doublings, MAX_BACKOFF)
            row.not_before = row.next_sync_at
            if row.failures >= MAX_FAILURES and row.state != AccountState.FAILING:
                row.state = AccountState.FAILING
                row.version += 1
                await tell(session, r.org_id, r.user_id, r.account_id)
                return Outcome.FAILING
            return outcome
    except Lost:
        return Outcome.LOST


async def _waiting(r: Round, session: AsyncSession) -> bool:
    """Whether something of the links the round sent for still waits to be sent that
    it did not leave on purpose (review R13b-10), a copy due meanwhile or a copy's
    remote deletion kept meanwhile included (task 16, R16-1), unless one failed for now
    (RC16-3: the next round, not at once)."""
    deletions = RemoteDeletionRepository(session, r.org_id)
    if not r.deletions_waiting and await deletions.holds(r.account_id):
        return True
    if not r.pushed:
        return False
    links, calendars = zip(*r.pushed, strict=True)
    actor = await r.actor(session)
    if await EventLinkRepository(session, r.org_id).unsettled(
        links, sorted(r.left), calendars, actor
    ):
        return True
    if not r.copied:  # a mark falling during the round cannot wake it (re-check RC-M10b-6)
        return False
    return bool(await copies.due_for(session, actor, r.account_id, r.clock.now(), 1))
