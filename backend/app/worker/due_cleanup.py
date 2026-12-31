"""The due loop's cleanup (`due.py`, plan M7 decision 1; split from it, review M11c
RM11C-5): at most every CLEANUP_EVERY_SECONDS, in batches of the loop's
`cleanup_batch` (one transaction each), the automations' log
(`automations/upkeep_repository.py`), `/mcp`'s call rows (`mcp_tools/repository.py`),
past reminder notifications
(`calendars/reminder_upkeep.py`, at most every REMINDER_CLEANUP_EVERY_SECONDS: an empty
pass walks the calendar notifications), expired rows (`upkeep.py`), with the
periods of `core/retention.py`, and the conversion rows text attachments of before
the conversion lack (`wiki/conversion_repository.backfill`, plan M5 rest decision 5:
at most every BACKFILL_EVERY_SECONDS one batch of BACKFILL_BATCH, oldest first, so
old files come in slowly and never crowd new uploads out of the conversion loop;
a walk reads on by id from the last one queued until a pass finds the rest, review
M5 RA3-6; then a new walk begins from the start every BACKFILL_REWALK_SECONDS, and at
once when maintenance ends, module review MA5-1: a 1.1.0 API during the rollout and a
restored archive leave attachments without a row).
Each part runs whatever the others did; the first error is raised after the last
(review G3-2). No batch begins once maintenance did (audit AU3-1).

Buried files (`core/storage_tombstones.py`) go in a task of their own beside the loop
(`files_loop`, audit AU3-2), since a file store may be slow: at most every
CLEANUP_EVERY_SECONDS a pass of FILES_SECONDS at most, FILES_BATCH a transaction, asking
before each file whether maintenance began: a replace counts on the files it finds.

`DueLoop` takes it as a base class."""

import asyncio
import logging
import time
import uuid
from collections.abc import Awaitable, Callable
from contextlib import suppress

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.clock import Clock
from app.core.config import get_settings
from app.core.db import Database
from app.core.models_base import utcnow
from app.core.retention import upkeep_after
from app.core.storage import get_storage
from app.core.storage_tombstones import remove_buried
from app.modules.automations.upkeep_repository import UpkeepRepository
from app.modules.calendars.reminder_upkeep import delete_reminders_before
from app.modules.mcp_tools.repository import delete_calls_before
from app.modules.wiki.attachment_files import blob_in_use
from app.modules.wiki.conversion_repository import ConversionRepository
from app.worker.upkeep import run_upkeep

FIRING_RETENTION = upkeep_after("automation_firing")  # terms (with the events they took)
EVENT_RETENTION = upkeep_after("automation_event")  # events a term took, after that term
MCP_CALL_RETENTION = upkeep_after("mcp_call")  # `/mcp`'s call rows
REMINDER_NOTICE_RETENTION = upkeep_after("notification")  # after a reminder's occurrence
CLEANUP_BATCH = 1000
CLEANUP_EVERY_SECONDS = 60.0
FILES_BATCH = 100  # buried files a transaction: it holds each one's lock
FILES_SECONDS = 30.0  # a pass over buried files ends after this long, at a file's end
REMINDER_CLEANUP_EVERY_SECONDS = 3600.0  # re-check M10a, nit A-6
BACKFILL_EVERY_SECONDS = 600.0
BACKFILL_REWALK_SECONDS = 3600.0  # a walk ended: the next begins this much later
BACKFILL_BATCH = 200

logger = logging.getLogger(__name__)


class DueCleanup:
    """The cleanup half of `DueLoop`; the loop sets these in its `__init__`."""

    database: Database
    clock: Clock
    paused: Callable[[], bool]
    cleanup_batch: int
    _last_cleanup: float | None
    _last_reminder_cleanup: float | None
    _last_backfill: float | None
    _backfilled_to: uuid.UUID | None  # the last attachment the backfill queued
    _backfill_done: bool  # a pass found fewer than a batch: the walk ended

    async def cleanup_if_due(self) -> tuple[int, int, int] | None:
        """`cleanup` at most every CLEANUP_EVERY_SECONDS; None when not yet."""
        now = time.monotonic()
        if self._last_cleanup is not None and now - self._last_cleanup < CLEANUP_EVERY_SECONDS:
            return None
        self._last_cleanup = now
        errors: list[Exception] = []
        removed = await _part("log", self.cleanup(), errors, (0, 0, 0))
        last = self._last_reminder_cleanup
        if last is None or now - last >= REMINDER_CLEANUP_EVERY_SECONDS:
            self._last_reminder_cleanup = now
            await _part("reminder_notices", self.remove_reminder_notices(), errors, 0)
        every = BACKFILL_REWALK_SECONDS if self._backfill_done else BACKFILL_EVERY_SECONDS
        if self._last_backfill is None or now - self._last_backfill >= every:
            self._last_backfill = now
            await _part("conversion_backfill", self.backfill_conversions(), errors, 0)
        expiry = run_upkeep(  # expiry at the wall time (`upkeep.py`)
            self.database,
            wall=utcnow(),
            now=self.clock.now(),
            limit=self.cleanup_batch,
            paused=self.paused,
        )
        await _part("expiry", expiry, errors, None)
        if errors:  # each part had its turn; the first error is the round's (G3-2)
            raise errors[0]
        return removed

    async def cleanup(self) -> tuple[int, int, int]:
        """Remove what the log no longer needs, batch by batch (one transaction each):
        events a term took more than EVENT_RETENTION ago, events waiting with a deleted
        rule or (taken in more than EVENT_RETENTION ago) one that is paused or starts no
        run, then terms older than FIRING_RETENTION; never what an open run may read, never
        what a rule due now is about to fire. Then `/mcp`'s call rows older than MCP_CALL_RETENTION.
        How many terms, events and call rows."""
        now, limit = self.clock.now(), self.cleanup_batch
        events = await self._batches(
            lambda s: UpkeepRepository(s).delete_events_taken_before(now - EVENT_RETENTION, limit)
        )
        events += await self._batches(
            lambda s: UpkeepRepository(s).delete_waiting_too_long(now - EVENT_RETENTION, now, limit)
        )
        terms = await self._batches(
            lambda s: UpkeepRepository(s).delete_terms_before(now - FIRING_RETENTION, limit)
        )
        calls = await self._batches(
            lambda s: delete_calls_before(s, now - MCP_CALL_RETENTION, limit)
        )
        return terms, events, calls

    async def files_loop(self, stop: asyncio.Event) -> None:
        """`remove_buried_files` every CLEANUP_EVERY_SECONDS until `stop`; a failed pass
        is logged and its files wait for the next."""
        while not stop.is_set():
            await _part("buried_files", self.remove_buried_files(stop), [], 0)
            with suppress(TimeoutError):
                await asyncio.wait_for(stop.wait(), timeout=CLEANUP_EVERY_SECONDS)

    async def remove_buried_files(self, stop: asyncio.Event | None = None) -> int:
        """Remove the files of tombstones older than their grace that no attachment
        uses again, batch by batch (one transaction each); how many files. No further
        file once maintenance began, `stop` is set or FILES_SECONDS passed."""
        until = time.monotonic() + FILES_SECONDS

        def halted() -> bool:
            stopping = stop is not None and stop.is_set()
            return self.paused() or stopping or time.monotonic() >= until

        storage, now, limit = get_storage(), self.clock.now(), min(self.cleanup_batch, FILES_BATCH)
        files = 0
        while not halted():
            async with self.database.session_factory() as session, session.begin():
                taken, removed = await remove_buried(
                    session, storage, now, blob_in_use, limit, halted
                )
            files += removed
            if taken < limit:
                break
        return files

    async def remove_reminder_notices(self) -> int:
        """Remove reminder notifications whose occurrence began more than
        REMINDER_NOTICE_RETENTION ago, batch by batch; how many."""
        cutoff = self.clock.now() - REMINDER_NOTICE_RETENTION
        return await self._batches(lambda s: delete_reminders_before(s, cutoff, self.cleanup_batch))

    async def backfill_conversions(self) -> int:
        """Queue one batch of convertible attachments that have no conversion row yet (made
        before conversions were kept, by a 1.1.0 API during the rollout, or restored
        from an older archive), oldest first, due now; how many. Each pass reads on
        after the last one it queued (review M5 RA3-6); once a pass found fewer than a
        batch the walk ended, and the next pass begins a new one from the start (module
        review MA5-1; `cleanup_if_due` asks for it only every BACKFILL_REWALK_SECONDS).
        PDF and Office files in the other lane follow HERD_CONVERT_DOCLING in the same
        pass (`follow_the_switch`)."""
        if self._backfill_done:
            self.forget_backfill()
        async with self.database.session_factory() as session, session.begin():
            rows, now = ConversionRepository(session), self.clock.now()
            docling = get_settings().convert_docling
            moved = await rows.follow_the_switch(now, BACKFILL_BATCH, docling=docling)
            made = await rows.backfill(
                now, BACKFILL_BATCH, docling=docling, after=self._backfilled_to
            )
        if made:
            self._backfilled_to = made[-1]
        self._backfill_done = max(len(made), moved) < BACKFILL_BATCH
        return len(made)

    def forget_backfill(self) -> None:
        """Begin the next walk from the start (MA5-1)."""
        self._backfilled_to = None
        self._backfill_done = False

    def after_maintenance(self) -> None:
        """Maintenance ended (a restore or replace may have put older attachments
        back): a new walk from the start, at the next cleanup round (MA5-1)."""
        self.forget_backfill()
        self._last_backfill = None
        self._last_cleanup = None

    async def _batches(self, step: Callable[[AsyncSession], Awaitable[int]]) -> int:
        removed = 0
        while not self.paused():
            async with self.database.session_factory() as session, session.begin():
                count = await step(session)
            removed += count
            if count < self.cleanup_batch:
                break
        return removed


async def _part[T](name: str, work: Awaitable[T], errors: list[Exception], fallback: T) -> T:
    """One part of the cleanup, whatever the others did (review G3-2): its error is
    logged by the part's name and noted in `errors`, and `fallback` returned."""
    try:
        return await work
    except Exception as exc:
        logger.warning("due.cleanup_part_failed", extra={"part": name, "error": type(exc).__name__})
        errors.append(exc)
        return fallback
