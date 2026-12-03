"""The linked calendars' sync loop (plan M10 decision 13, I15, task 13b): a loop of its
own in the worker, beside the due loop (which never calls the network) and the
subscriptions' fetch loop.

A round claims up to `SYNC_AT_ONCE` due accounts (`lease_repository.claim`: `SKIP
LOCKED`, leased for `LEASE`, committed at once; `CalendarAccount.due`: active or
failing, its time come, its person active and no guest, the organisation's switch on;
only accounts of a provider this worker serves) and runs one round of each at the same
time (`engine.sync_account`, given the lease and version it was claimed with: a round
that outlives its lease, or whose account its person changed meanwhile, writes nothing
more). In maintenance (`paused`) a round claims nothing, and a round begun before
writes nothing more (asked before each transaction). Outcomes and what the rounds did
with events are counted after their commits (`herd_calendar_sync_rounds_total` by
provider and outcome, `herd_calendar_sync_events_total`), never content. A round
awaits all its accounts, even when one raised. The time comes from a `Clock`. Outside
the worker's readiness, like the run, due and fetch loops; served by
`round_loop.RoundLoop`.

A round lasting past `LEASE` stops at its next write by the clock, even with no other
worker to take the lease over (review R13b-2); a round reads at most
`pull.PAGES_PER_ROUND` pages of a link and each provider call has its time limit
(`sync/context.PROVIDER_CALL_SECONDS`). The pages it wrote, their token or its next
page stay, and the next round goes on from there.
"""

import asyncio
import uuid
from collections import Counter
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from datetime import datetime, timedelta

from app.core.clock import SYSTEM_CLOCK, Clock
from app.core.config import Settings, get_settings
from app.core.db import Database
from app.modules.calendars.lease_repository import claim
from app.modules.calendars.sync import repository
from app.modules.calendars.sync.engine import Outcome, Result, sync_account
from app.modules.calendars.sync.metrics import SYNC_EVENTS, SYNC_ROUNDS
from app.modules.calendars.sync.models import CalendarAccount
from app.modules.calendars.sync.provider import SyncProvider
from app.modules.calendars.sync.providers import PROVIDERS
from app.modules.maintenance.cache import in_maintenance
from app.worker.round_loop import RoundLoop

SYNC_AT_ONCE = 4
LEASE = timedelta(minutes=10)
POLL_SECONDS = 15.0
__all__ = ["LEASE", "PROVIDERS", "SYNC_AT_ONCE", "CalendarSync", "Ran"]


@dataclass(frozen=True, slots=True)
class Ran:
    """One account's round and the name of its provider."""

    provider: str
    result: Result


class CalendarSync(RoundLoop):
    poll_seconds = POLL_SECONDS
    failed_event = "calendar.sync_pass_failed"

    def __init__(
        self,
        database: Database,
        *,
        providers: Mapping[str, SyncProvider],
        clock: Clock = SYSTEM_CLOCK,
        paused: Callable[[], bool] = in_maintenance,
        settings: Callable[[], Settings] = get_settings,
    ) -> None:
        self.database = database
        self.providers = dict(providers)
        self.clock = clock
        self.paused = paused
        self.settings = settings

    async def round(self) -> bool:
        """Claim and sync due accounts; whether more may be due."""
        if self.paused() or not self.providers:
            return False
        async with self.database.session_factory() as session, session.begin():
            claimed = await claim(
                session,
                CalendarAccount,
                now=self.clock.now(),
                lease=LEASE,
                limit=SYNC_AT_ONCE,
                among=CalendarAccount.provider.in_(sorted(self.providers)),
            )
        outcomes = await asyncio.gather(
            *(self.one(account_id, until, version) for account_id, until, version in claimed),
            return_exceptions=True,
        )
        errors = [o for o in outcomes if isinstance(o, BaseException)]
        for outcome in outcomes:
            if isinstance(outcome, Ran):
                result = outcome.result
                SYNC_ROUNDS.labels(provider=outcome.provider, outcome=result.outcome).inc()
                for kind, count in result.counts.items():
                    SYNC_EVENTS.labels(kind=kind).inc(count)
        if errors:  # the account heals when its lease runs out
            raise errors[0]
        return len(claimed) == SYNC_AT_ONCE

    async def one(self, account_id: uuid.UUID, until: datetime, version: int) -> Ran:
        """One claimed account's round (claimed at `version` with the lease `until`),
        with its provider's name (a metric label: `google`, `caldav`)."""
        async with self.database.session_factory() as session:
            found = await repository.account(session, account_id)
            kind = None if found is None else str(found.provider)
        provider = self.providers.get(kind or "")
        if kind is None or provider is None:  # gone meanwhile
            return Ran(kind or "unknown", Result(Outcome.LOST, Counter()))
        return Ran(kind, await self._sync(account_id, provider, until, version))

    async def _sync(
        self, account_id: uuid.UUID, provider: SyncProvider, until: datetime, version: int
    ) -> Result:
        return await sync_account(
            self.database,
            account_id,
            provider,
            self.clock,
            until=until,
            version=version,
            paused=self.paused,
            settings=self.settings,
        )
