"""The worker's due loop (plan M7 decision 1): what has come due happens here, exactly
once across any number of workers, without DBOS. Every POLL_SECONDS (and at once after
a round that found work) a round runs each of its parts, whatever the others did; the
first error goes on to `serve`, which logs it and waits before the next round. Each
part describes itself in its module:

- due automations: `automations/firing.py` (at most BATCH per round);
- due reminders: `calendar_due.py`;
- the daily page review: `wiki/review_pass.py` (at most REVIEW_STEPS per round);
- at most every CLEANUP_EVERY_SECONDS the cleanup: `due_cleanup.py`, whose buried files
  go in a task of their own beside the rounds (`files_loop`).

In maintenance (`paused`, plan M9 decision 9) a round does nothing; the first round
after it begins the conversion backfill anew (module review M5 MA5-1). The time comes from
a `Clock` (`app.core.clock`). The gauges are read every METRICS_SECONDS, the
automations' (`automations/metrics.py`), then the calendar's (`calendars/gauges.py`),
mail's, Drive's, the conversion's (`wiki/conversion_gauges.py`) and the index's
(`search/gauges.py`) in steps of their
own. Up to three database connections at a time; outside the worker's readiness.
"""

import asyncio
import logging
import uuid
from collections.abc import Awaitable, Callable
from contextlib import suppress
from datetime import datetime

from app.core.clock import SYSTEM_CLOCK, Clock
from app.core.config import get_settings
from app.core.db import Database
from app.modules.automations.firing import Fired, fire_next, set_aside
from app.modules.automations.metrics import automation_metrics, update_automation_gauges
from app.modules.calendars.gauges import (
    calendar_gauges,
    calendar_lags_held,
    update_calendar_gauges,
)
from app.modules.drive.gauges import drive_gauges, update_drive_gauges
from app.modules.mail.gauges import mail_gauges, mail_lag_held, update_mail_gauges
from app.modules.maintenance.cache import in_maintenance
from app.modules.search import embedder
from app.modules.search.gauges import index_gauges, index_lag_held, update_index_gauges
from app.modules.wiki.conversion_gauges import (
    conversion_gauges,
    conversion_lag_held,
    update_conversion_gauges,
)
from app.modules.wiki.review_pass import Step, review_next
from app.worker.calendar_due import CalendarDue
from app.worker.due_cleanup import (
    CLEANUP_BATCH,
    CLEANUP_EVERY_SECONDS,
    EVENT_RETENTION,
    FIRING_RETENTION,
    MCP_CALL_RETENTION,
    REMINDER_CLEANUP_EVERY_SECONDS,
    REMINDER_NOTICE_RETENTION,
    DueCleanup,
)

logger = logging.getLogger(__name__)
__all__ = [
    "CLEANUP_BATCH",
    "CLEANUP_EVERY_SECONDS",
    "EVENT_RETENTION",
    "FIRING_RETENTION",
    "MCP_CALL_RETENTION",
    "REMINDER_CLEANUP_EVERY_SECONDS",
    "REMINDER_NOTICE_RETENTION",
    "DueLoop",
]

POLL_SECONDS = 5.0
BATCH = 50
REVIEW_STEPS = 20
MAX_ERROR_WAIT_SECONDS = 30.0
METRICS_SECONDS = 10.0
STOP_SECONDS = 5.0  # a file being removed when the worker stops may end this long


class DueLoop(DueCleanup):
    def __init__(
        self,
        database: Database,
        *,
        clock: Clock = SYSTEM_CLOCK,
        cleanup_batch: int = CLEANUP_BATCH,
        paused: Callable[[], bool] = in_maintenance,
    ) -> None:
        self.database = database
        self.clock = clock
        self.paused = paused
        self.cleanup_batch = cleanup_batch
        self._last_cleanup: float | None = None
        self._last_reminder_cleanup: float | None = None
        self._last_backfill: float | None = None
        self._backfilled_to: uuid.UUID | None = None
        self._backfill_done = False
        self._was_paused = False
        self.metrics = automation_metrics()  # only processes with a worker export these
        calendar_gauges()
        mail_gauges()
        drive_gauges()
        conversion_gauges()
        index_gauges()
        self.calendar = CalendarDue(database, clock=clock, paused=paused)

    async def serve(self, stop: asyncio.Event) -> None:
        metering = asyncio.create_task(self._metrics_loop(stop))
        filing = asyncio.create_task(self.files_loop(stop))
        try:
            await self._serve(stop)
            await asyncio.wait({filing}, timeout=STOP_SECONDS)
        finally:
            for task in (metering, filing):
                task.cancel()
            await asyncio.gather(metering, filing, return_exceptions=True)

    async def _serve(self, stop: asyncio.Event) -> None:
        failures = 0
        while not stop.is_set():
            more = False
            try:
                more = await self.round()
                failures = 0
            except Exception as exc:  # the term stays due; the next pass fires it
                failures += 1
                logger.warning("automations.pass_failed", extra={"error": type(exc).__name__})
            if more:
                continue  # more may be due
            wait = min(2.0**failures, MAX_ERROR_WAIT_SECONDS) if failures else POLL_SECONDS
            with suppress(TimeoutError):
                await asyncio.wait_for(stop.wait(), timeout=wait)

    async def round(self) -> bool:
        """Fire due automations and reminders, then review steps, then the cleanup if
        due, each whatever the others did; whether more may be due. The first error is
        raised once all had their turn. Nothing in maintenance."""
        if self.paused():
            self._was_paused = True
            return False
        if self._was_paused:  # maintenance ended: walk the backfill anew (MA5-1)
            self._was_paused = False
            self.after_maintenance()
        errors: list[Exception] = []
        fired = await _guarded(self.pass_once(), errors, 0)
        reminded = await _guarded(self.calendar.round(), errors, False)
        steps = await _guarded(self.review_once(), errors, 0)
        await _guarded(self.cleanup_if_due(), errors, None)
        if errors:
            raise errors[0]
        return fired == BATCH or reminded or steps == REVIEW_STEPS

    async def review_once(self) -> int:
        """Steps of the daily page review, one transaction each, until every space is
        checked for today or REVIEW_STEPS were tried; how many were taken. A space
        whose step fails is passed over for the rest of the round."""
        steps, tried, failed = 0, 0, set[uuid.UUID]()
        while tried < REVIEW_STEPS:
            tried += 1
            held: list[uuid.UUID] = []
            try:
                step = await self.review_step(failed, held.append)
            except Exception as exc:
                if not held:
                    raise
                failed.add(held[-1])
                logger.warning(
                    "wiki.review_step_failed",
                    extra={"space_id": str(held[-1]), "error": type(exc).__name__},
                )
                continue
            if step is None:
                break
            steps += 1
        return steps

    async def review_step(
        self,
        skip: set[uuid.UUID] | None = None,
        claimed: Callable[[uuid.UUID], None] | None = None,
    ) -> Step | None:
        async with self.database.session_factory() as session, session.begin():
            step = await review_next(session, self.clock.now(), skip=skip or (), claimed=claimed)
        if step is not None:  # committed
            self.metrics.review_reminders.inc(step.reminded)
        return step

    async def pass_once(self) -> int:
        """Fire due automations, one transaction each, until none is due or BATCH
        were tried (fired, held up or set aside); how many."""
        tried = 0
        while tried < BATCH:
            if not await self.fire_one():
                break
            tried += 1
        return tried

    async def fire_one(self) -> Fired | bool | None:
        """The term fired; True: one set aside or a rule still held up; None: none due."""
        held: list[tuple[uuid.UUID, datetime]] = []
        try:
            async with self.database.session_factory() as session, session.begin():
                found = await fire_next(
                    session, self.clock.now(), claimed=lambda a, d: held.append((a, d))
                )
        except Exception as exc:
            if not held:
                raise  # nothing claimed (the claim, the connection): `serve` waits
            automation_id, due_at = held[-1]
            logger.warning(
                "automations.term_failed",
                extra={"automation_id": str(automation_id), "error": type(exc).__name__},
            )
            async with self.database.session_factory() as session, session.begin():
                aside = await set_aside(session, automation_id, due_at, self.clock.now())
            if aside:  # committed
                self.metrics.set_aside.inc()
            return True
        if isinstance(found, Fired):  # committed
            self.metrics.firings.labels(outcome=found.label).inc()
        return found

    async def _metrics_loop(self, stop: asyncio.Event) -> None:
        while not stop.is_set():
            await self.update_metrics()
            with suppress(TimeoutError):
                await asyncio.wait_for(stop.wait(), timeout=METRICS_SECONDS)

    async def update_metrics(self) -> None:
        """The gauges, read from the database at the loop's clock: the automations'
        first, then the calendar's, then mail's, Drive's and the conversion's, each in
        its own step with its own timeout, so a calendar query that fails or hangs
        never leaves `herd_automations_*` stale (review R21-2). A failed step is
        logged; the next round tries again."""
        now = self.clock.now()
        await _metered("automations.metrics_failed", self._automation_gauges(now))
        await _metered("calendar.metrics_failed", self._calendar_gauges(now))
        await _metered("mail.metrics_failed", self._mail_gauges(now))
        await _metered("drive.metrics_failed", self._drive_gauges())
        await _metered("conversion.metrics_failed", self._conversion_gauges(now))
        await _metered("index.metrics_failed", self._index_gauges(now))

    async def _automation_gauges(self, now: datetime) -> None:
        async with self.database.session_factory() as session:
            await update_automation_gauges(session, now)

    async def _calendar_gauges(self, now: datetime) -> None:
        if self.paused():  # maintenance: the calendar's loops wait on purpose (R21-8)
            calendar_lags_held()
            return
        async with self.database.session_factory() as session:
            await update_calendar_gauges(session, now)

    async def _mail_gauges(self, now: datetime) -> None:
        if self.paused():  # maintenance: the intake waits on purpose
            mail_lag_held()
            return
        async with self.database.session_factory() as session:
            await update_mail_gauges(session, now)

    async def _drive_gauges(self) -> None:
        if self.paused():  # maintenance: the counts keep their last values
            return
        async with self.database.session_factory() as session:
            await update_drive_gauges(session)

    async def _conversion_gauges(self, now: datetime) -> None:
        if self.paused():  # maintenance: the conversion loop waits on purpose
            conversion_lag_held()
            return
        async with self.database.session_factory() as session:
            await update_conversion_gauges(session, now)

    async def _index_gauges(self, now: datetime) -> None:
        if self.paused():  # maintenance: the index loop waits on purpose
            index_lag_held()
            return
        async with self.database.session_factory() as session:
            semantic = embedder.wanted(get_settings())
            await update_index_gauges(session, now, semantic=semantic)


async def _metered(event: str, work: Awaitable[None]) -> None:
    """One step of the gauges within METRICS_SECONDS; its error is logged, not raised."""
    try:
        async with asyncio.timeout(METRICS_SECONDS):
            await work
    except Exception as exc:  # the next round tries again
        logger.warning(event, extra={"error": type(exc).__name__})


async def _guarded[T](work: Awaitable[T], errors: list[Exception], fallback: T) -> T:
    """`work`'s result; an error is noted in `errors` and `fallback` returned."""
    try:
        return await work
    except Exception as exc:
        errors.append(exc)
        return fallback
