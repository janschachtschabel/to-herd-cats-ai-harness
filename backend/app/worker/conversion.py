"""The conversion of attachments to Markdown (plan M5 rest, decisions 6 and 7, task 3): a
loop of its own in the worker (roles `worker` and `all`), beside the due loop.

A loop serves one lane (`lane`, `conversion/lanes.py`; the worker's: `text`) and never
claims a row of the other (task 8). The lane `docling` is the role `convert`'s
(`app/convert/main.py`): the same steps and outcomes with its own size, wall time and
child (`conversion/docling_bounded.py`), spooled into the process's temporary directory,
as that role mounts the attachments read only.

A round claims up to `AT_ONCE` due rows (`lease_repository.claim`: `SKIP LOCKED`,
leased for `lease_for(settings)`, committed at once; `AttachmentConversion.due`: queued
and its time come; the longest due first, ties by id) and converts them, each in three
steps:

1. a short transaction counts the attempt and copies what to read
   (`conversion_outcome.begun`: the file's key, type and size; nothing for a row changed
   or taken over since the claim; a row begun five times without any outcome, as a file
   that takes the whole process down leaves it, is given up, review M5 RA8-7);
2. with no transaction and no pooled connection (U4): a file larger than
   `HERD_CONVERT_MAX_BYTES` (a PDF or Office file: `documents.MAX_BYTES`) is
   `conversion.too_large` without opening the storage;
   else the file is copied from `Storage.open` into a spool file (`core/spool`, at most
   that size) and converted by `conversion.bounded.convert_bounded` in a child under
   `HERD_CONVERT_CPU_SECONDS`;
3. one transaction writes the outcome only at the lease and version claimed
   (`conversion_outcome.held`), and only while not in maintenance (asked again right
   before: a conversion begun before writes nothing, its lease runs out).

Outcomes: `done`; `too_large`, `too_costly` (every failure of the child), `empty` (no
text), `protected` (a password); a failing storage (`StorageUnavailable`, a file
missing, an error writing the spool) is passing: due again after 1, 2, 4, 8 minutes, the
fifth `unavailable`; any other error of a conversion or of writing its outcome (review
M5 RA3-1) is counted against the row the same way, the fifth `conversion.error`, logged
`conversion.unexpected` with its class; the process's child slots full (`Busy`): the
lease given back, due in a minute, and the attempt too, as where the process stops in
good order (due at once). Each outcome is counted after its commit
(`herd_conversions_total`). Never a byte, a name or a text of a file in a log (U1).

The lease (review M5 RA3-3) always outlasts the longest a child may run
(`bounded.WALL_FACTOR` times `HERD_CONVERT_CPU_SECONDS`) by `LEASE_MARGIN` for reading
the file and waiting for a slot, and is never shorter than `LEASE`, so an outcome is
written before another worker may take the row.

`AT_ONCE` is 1 (review M5 RA3-4): one child at a time beside the worker, whose memory
limit must hold the worker and one child at `HERD_CONVERT_MAX_BYTES`
(`docs/CONFIGURATION.md`).

The outbox's NOTIFY wakes the loop (`wake`, set by `Worker._woken`: an upload commits
with `attachment.uploaded`); otherwise it looks every `POLL_SECONDS` (a wiki import
emits no event: its files are taken by the next look). At most `AT_ONCE` + 1 database
connections at a time, none while a child converts.
"""

import asyncio
import logging
import os
import tempfile
import uuid
from collections.abc import Callable
from contextlib import suppress
from datetime import datetime, timedelta
from pathlib import Path
from typing import BinaryIO

from app.core.clock import SYSTEM_CLOCK, Clock
from app.core.config import Settings, get_settings
from app.core.db import Database
from app.core.spool import spool_dir
from app.core.storage import Storage, StorageUnavailable, StoredFileMissing, get_storage
from app.modules.calendars.lease_repository import claim
from app.modules.conversion import documents, office_limits
from app.modules.conversion.bounded import (
    WALL_FACTOR,
    Busy,
    PasswordNeeded,
    TooCostly,
    convert_bounded,
)
from app.modules.conversion.docling_bounded import Limits, TooLarge, convert_docling, spool
from app.modules.conversion.docling_models import FOLDER
from app.modules.conversion.lanes import DOCUMENT_TYPES, Lane
from app.modules.conversion.registry import Markdown
from app.modules.maintenance.cache import in_maintenance
from app.modules.wiki import conversion_metrics, conversion_outcome
from app.modules.wiki.conversion_models import AttachmentConversion
from app.modules.wiki.conversion_repository import ToConvert
from app.worker import conversion_writes as writes
from app.worker.round_loop import RoundLoop

logger = logging.getLogger(__name__)

AT_ONCE = 1
LEASE = timedelta(minutes=5)  # the shortest lease
LEASE_MARGIN = timedelta(seconds=60)
POLL_SECONDS = 15.0
STOP_SECONDS = 5.0  # for giving a file back when the process stops


def lease_for(settings: Settings, lane: Lane = Lane.TEXT) -> timedelta:
    """A lease longer than the child's longest wall time plus `LEASE_MARGIN`."""
    wall = WALL_FACTOR * settings.convert_cpu_seconds
    if lane is Lane.DOCLING:
        wall = settings.convert_docling_seconds
    return max(LEASE, timedelta(seconds=wall) + LEASE_MARGIN)


def docling_limits(settings: Settings) -> Limits:
    """What one file may take of Docling; the role starts only with both paths set."""
    if settings.convert_docling_python is None or settings.model_dir is None:
        raise RuntimeError("the role convert runs without its environment")
    return Limits(
        python=settings.convert_docling_python,
        models=settings.model_dir / FOLDER,
        seconds=settings.convert_docling_seconds,
        memory_mb=settings.convert_docling_memory_mb,
        ocr=settings.convert_ocr,
    )


class _Passing(Exception):
    """The storage or the spool failed: worth another attempt later."""


_REFUSED: dict[type[Exception], str] = {
    TooLarge: writes.TOO_LARGE,
    office_limits.TooLarge: writes.TOO_LARGE,
    TooCostly: writes.TOO_COSTLY,
    PasswordNeeded: writes.PROTECTED,
}


class ConversionLoop(RoundLoop):
    poll_seconds = POLL_SECONDS
    failed_event = "conversion.round_failed"

    def __init__(
        self,
        database: Database,
        *,
        clock: Clock = SYSTEM_CLOCK,
        paused: Callable[[], bool] = in_maintenance,
        settings: Callable[[], Settings] = get_settings,
        storage: Storage | None = None,
        lane: Lane = Lane.TEXT,
    ) -> None:
        self.database = database
        self.clock = clock
        self.paused = paused
        self.settings = settings
        self.storage = storage
        self.lane = lane
        self.wake: asyncio.Event = asyncio.Event()

    async def round(self) -> bool:
        """Claim and convert due rows; whether more may be due."""
        if self.paused():
            return False
        async with self.database.session_factory() as session, session.begin():
            claimed = await claim(
                session,
                AttachmentConversion,
                now=self.clock.now(),
                lease=lease_for(self.settings(), self.lane),
                limit=AT_ONCE,
                among=AttachmentConversion.lane == self.lane.value,
            )
        outcomes = await asyncio.gather(
            *(self.one(row_id, until, version) for row_id, until, version in claimed),
            return_exceptions=True,
        )
        for outcome in outcomes:
            if isinstance(outcome, str):
                conversion_metrics.converted(outcome)
        errors = [o for o in outcomes if isinstance(o, BaseException)]
        if errors:  # not even its failure could be written: the lease runs out
            raise errors[0]
        return len(claimed) == AT_ONCE

    async def one(self, attachment_id: uuid.UUID, until: datetime, version: int) -> str | None:
        """Convert one claimed row; the outcome written (None: nothing written)."""
        async with self.database.session_factory() as session, session.begin():
            now = self.clock.now()
            found = await conversion_outcome.begun(session, attachment_id, until, version, now)
        if found is None:
            return None
        if isinstance(found, conversion_outcome.GivenUp):
            return "error"
        try:
            return await self._settle(attachment_id, until, version, found)
        except asyncio.CancelledError:  # an orderly stop: nothing counted, due at once
            with suppress(Exception):
                async with asyncio.timeout(STOP_SECONDS):
                    await self._write(attachment_id, until, version, writes.stopped)
            raise
        except Exception as exc:  # anything unexpected counts against the row
            logger.warning("conversion.unexpected", extra={"error": type(exc).__name__})
            return await self._write(attachment_id, until, version, writes.error)

    async def _settle(
        self, attachment_id: uuid.UUID, until: datetime, version: int, found: ToConvert
    ) -> str | None:
        settings = self.settings()
        if found.size > self._most(settings, found.mime):
            return await self._write(attachment_id, until, version, writes.failed(writes.TOO_LARGE))
        try:
            markdown = await self._convert(found, settings)
        except _Passing:
            return await self._write(attachment_id, until, version, writes.again)
        except Busy:
            await self._write(attachment_id, until, version, writes.released)
            return None
        except tuple(_REFUSED) as refused:
            word = _REFUSED[type(refused)]
            return await self._write(attachment_id, until, version, writes.failed(word))
        if not markdown.text.strip():
            return await self._write(attachment_id, until, version, writes.failed(writes.EMPTY))
        return await self._write(attachment_id, until, version, writes.done(markdown))

    def _most(self, settings: Settings, mime: str) -> int:
        if self.lane is Lane.DOCLING:
            return settings.convert_docling_max_bytes
        return documents.MAX_BYTES if mime in DOCUMENT_TYPES else settings.convert_max_bytes

    async def _convert(self, found: ToConvert, settings: Settings) -> Markdown:
        docling = self.lane is Lane.DOCLING
        directory = spool() if docling else spool_dir()
        try:
            directory.mkdir(parents=True, exist_ok=True)
            handle, name = tempfile.mkstemp(dir=directory)
        except OSError:
            raise _Passing from None
        path = Path(name)  # noqa: ASYNC240 - a name only, nothing is read here
        try:
            with os.fdopen(handle, "wb") as spooled:
                await self._copy(found.storage_key, spooled, self._most(settings, found.mime))
            if docling:
                return await convert_docling(path, found.mime, docling_limits(settings))
            return await convert_bounded(path, found.mime, cpu_seconds=settings.convert_cpu_seconds)
        finally:
            with suppress(OSError):
                await asyncio.to_thread(path.unlink)

    async def _copy(self, key: str, spooled: BinaryIO, limit: int) -> None:
        storage = self.storage or get_storage()
        written = 0
        try:
            chunks = await storage.open(key)
            async for chunk in chunks:
                written += len(chunk)
                if written > limit:
                    raise TooLarge
                await asyncio.to_thread(spooled.write, chunk)
        except (StorageUnavailable, StoredFileMissing, OSError):
            raise _Passing from None

    async def _write(
        self, attachment_id: uuid.UUID, until: datetime, version: int, write: writes.Write
    ) -> str | None:
        if self.paused():  # maintenance began meanwhile: the lease runs out
            return None
        async with self.database.session_factory() as session, session.begin():
            now = self.clock.now()
            row = await conversion_outcome.held(session, attachment_id, until, version, now)
            if row is None:
                return None
            outcome = await write(session, row, now)
            await session.flush()
        return outcome
