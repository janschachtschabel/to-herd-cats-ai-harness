"""The calendar subscriptions' fetch loop (plan M10 decision 11, I8): a loop of its own in
the worker, beside the due loop, which never calls the network (`calendar_due.py`).

A round claims up to `FETCH_AT_ONCE` due subscriptions (`lease_repository.claim`:
`SKIP LOCKED`, leased for `LEASE`; a short transaction, committed at once) and works
them at the same time, each:

1. reads what the fetch needs (a short transaction) and resolves the address (`enc:`),
   nothing when the row is paused or changed since its claim (review M10a, B-3);
2. fetches (`subscription_fetch.fetch`) with **no transaction open** and no pooled
   connection held: a hanging host holds nothing but its own task;
3. reads the file in a child process under limits (`ical_bounded.parse_bounded`, the
   import's gate of parsing slots), still with no transaction;
4. writes it in one transaction, behind the import's write gate
   (`import_gate.writing`): the row locked and still its own (`subscription_outcome.held`),
   the file mirrored as the system (`subscription_import.mirror`), the outcome kept;
   the ETag and the body's SHA-256 only when the file was written whole (not
   `partial`, not a first empty answer, which counts as `unchanged`). A body equal to
   the last one written whole is `unchanged` at once: neither parsed nor written
   (module review M10a, B-6; many servers send no ETag).

A failure is kept as its code (`subscription_outcome.failed`: backoff, the fifth in a
row pauses it and tells its moderators). Counted after the commit
(`herd_calendar_subscription_fetches_total{outcome}`). In maintenance (`paused`) a
round does nothing, and a fetch begun before writes nothing (asked again right before
each write; its lease runs out). A round awaits all its fetches, even when one raised.
The time comes from a `Clock`. At most `FETCH_AT_ONCE` + 1 database connections at a
time (the fetches' writes and a claim). Outside the worker's readiness, like the run
and due loops. When the worker stops, a round still waiting on a host is cancelled
(nothing it began is written; its rows' leases run out and another worker takes them),
so a hanging host never holds a shutdown.
"""

import asyncio
import hashlib
import logging
import uuid
from collections.abc import Awaitable, Callable
from contextlib import suppress
from datetime import datetime, timedelta

from app.core import secrets
from app.core.clock import SYSTEM_CLOCK, Clock
from app.core.config import Settings, get_settings
from app.core.db import Database
from app.core.errors import ValidationFailed
from app.modules.calendars import ical_bounded, import_gate, importing
from app.modules.calendars.ical.reading import Parsed
from app.modules.calendars.import_gate import ImportBusy
from app.modules.calendars.lease_repository import claim
from app.modules.calendars.metrics import SUBSCRIPTION_FETCHES
from app.modules.calendars.subscription_fetch import Fetched, FetchFailed, NotModified, fetch
from app.modules.calendars.subscription_import import mirror
from app.modules.calendars.subscription_models import CalendarSubscription
from app.modules.calendars.subscription_outcome import (
    Held,
    failed,
    held,
    let_go,
    released,
    succeeded,
)
from app.modules.calendars.subscription_repository import FetchRepository, ToFetch
from app.modules.maintenance.cache import in_maintenance

logger = logging.getLogger(__name__)

FETCH_AT_ONCE = 2
LEASE = timedelta(minutes=10)  # longer than a fetch, a parse and a write together
POLL_SECONDS = 15.0
MAX_ERROR_WAIT_SECONDS = 60.0
ERROR = "subscription.error"  # a failure of our own (logged with its class)

type Fetcher = Callable[..., Awaitable[Fetched | NotModified]]


def _digest(body: bytes) -> bytes:
    return hashlib.sha256(body).digest()


class CalendarFetch:
    def __init__(
        self,
        database: Database,
        *,
        clock: Clock = SYSTEM_CLOCK,
        paused: Callable[[], bool] = in_maintenance,
        settings: Callable[[], Settings] = get_settings,
        fetcher: Fetcher = fetch,
    ) -> None:
        self.database = database
        self.clock = clock
        self.paused = paused
        self.settings = settings
        self.fetcher = fetcher

    async def serve(self, stop: asyncio.Event) -> None:
        failures = 0
        while not stop.is_set():
            more = False
            try:
                more = await self._until_stopped(stop)
                failures = 0
            except Exception as exc:  # the claim failed: the rows stay due
                failures += 1
                logger.warning("calendar.fetch_pass_failed", extra={"error": type(exc).__name__})
            if more:
                continue
            wait = min(2.0**failures, MAX_ERROR_WAIT_SECONDS) if failures else POLL_SECONDS
            with suppress(TimeoutError):
                await asyncio.wait_for(stop.wait(), timeout=wait)

    async def _until_stopped(self, stop: asyncio.Event) -> bool:
        """A round, cancelled if the worker stops first (then: False)."""
        work = asyncio.ensure_future(self.round())
        stopping = asyncio.ensure_future(stop.wait())
        try:
            await asyncio.wait({work, stopping}, return_when=asyncio.FIRST_COMPLETED)
        finally:
            stopping.cancel()
            if not work.done():
                work.cancel()
                with suppress(asyncio.CancelledError):
                    await work
        return False if work.cancelled() else work.result()

    async def round(self) -> bool:
        """Claim and work due subscriptions; whether more may be due."""
        if self.paused():
            return False
        async with self.database.session_factory() as session, session.begin():
            claimed = await claim(
                session,
                CalendarSubscription,
                now=self.clock.now(),
                lease=LEASE,
                limit=FETCH_AT_ONCE,
            )
        # Every fetch is awaited, even when another raised (a database error): none is
        # left running unawaited past its round or a worker's stop (review 8b, R8b-5).
        outcomes = await asyncio.gather(
            *(self.one(sid, until, version) for sid, until, version in claimed),
            return_exceptions=True,
        )
        errors = [o for o in outcomes if isinstance(o, BaseException)]
        for outcome in outcomes:
            if isinstance(outcome, str):
                SUBSCRIPTION_FETCHES.labels(outcome=outcome).inc()
        if errors:  # the row heals when its lease runs out
            raise errors[0]
        return len(claimed) == FETCH_AT_ONCE

    async def one(self, subscription_id: uuid.UUID, until: datetime, version: int) -> str | None:
        """Fetch one claimed subscription (claimed at `version`); its outcome once
        committed (None: it was no longer ours, or changed since the claim: nothing
        written)."""
        async with self.database.session_factory() as session, session.begin():
            found = await FetchRepository(session).to_fetch(subscription_id, version)
            if found is None:  # changed since the claim: its lease goes back (nit B-3)
                await let_go(session, subscription_id, until)
        if found is None:
            return None
        try:
            got = await self._fetch(found)
            if isinstance(got, Fetched) and _digest(got.body) == found.body_sha256:
                return await self._write(found, until, got, None)  # the same body: unchanged
            if isinstance(got, Fetched):
                parsed = await ical_bounded.parse_bounded(
                    got.body,
                    default_zone=found.time_zone,
                    limit=importing.MAX_EVENTS,
                    cpu_seconds=self.settings().calendar_parse_cpu_seconds,
                )
                async with import_gate.writing().slot():
                    return await self._write(found, until, got, parsed)
            return await self._write(found, until, got, None)
        except FetchFailed as failure:
            return await self._failed(found, until, failure.code)
        except ValidationFailed as refused:  # the file took more to read than allowed
            return await self._failed(found, until, refused.code)
        except ImportBusy:
            return await self._release(found, until)
        except Exception as exc:
            logger.warning(
                "calendar.fetch_failed",
                extra={"subscription_id": str(found.id), "error": type(exc).__name__},
            )
            return await self._failed(found, until, ERROR)

    async def _fetch(self, found: ToFetch) -> Fetched | NotModified:
        try:
            url = secrets.resolve(found.url_ref).get_secret_value()
        except secrets.SecretUnavailable:
            raise FetchFailed("subscription.secret_unavailable") from None
        return await self.fetcher(url, etag=found.etag, settings=self.settings())

    async def _write(
        self, found: ToFetch, until: datetime, got: Fetched | NotModified, parsed: Parsed | None
    ) -> str | None:
        """The outcome in one transaction; a failure of the write rolls it all back
        and is kept by `_failed` in a transaction of its own."""
        if self.paused():  # maintenance began meanwhile: the lease runs out (R8b-6)
            return None
        interval = timedelta(minutes=self.settings().calendar_subscription_minutes)
        async with self.database.session_factory() as session, session.begin():
            state, row = await held(session, found.id, until, found.version)
            if state is not Held.OURS or row is None:
                return None
            now = self.clock.now()
            if isinstance(got, Fetched):
                if parsed is None:  # the body written last
                    succeeded(row, now, interval, got.etag, found.body_sha256)
                    return "unchanged"
                written = await mirror(session, row, parsed)
                if written.partial or written.held_empty:
                    succeeded(row, now, interval, None, None)
                else:
                    succeeded(row, now, interval, got.etag, _digest(got.body))
                return "unchanged" if written.held_empty else "fetched"
            succeeded(row, now, interval, found.etag, found.body_sha256)
            return "not_modified"

    async def _failed(self, found: ToFetch, until: datetime, code: str) -> str | None:
        if self.paused():
            return None
        interval = timedelta(minutes=self.settings().calendar_subscription_minutes)
        async with self.database.session_factory() as session, session.begin():
            state, row = await held(session, found.id, until, found.version)
            if state is not Held.OURS or row is None:
                return None
            paused = await failed(session, row, code, self.clock.now(), interval)
        return "paused" if paused else "failed"

    async def _release(self, found: ToFetch, until: datetime) -> str | None:
        if self.paused():
            return None
        async with self.database.session_factory() as session, session.begin():
            state, row = await held(session, found.id, until, found.version)
            if state is not Held.OURS or row is None:
                return None
            released(row, self.clock.now())
        return "busy"
