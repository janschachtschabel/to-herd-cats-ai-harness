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

1. a short transaction copies what to read (`ConversionRepository.to_convert`: the
   file's key, type and size; nothing for a row changed or taken over since the claim);
2. with no transaction and no pooled connection (U4): a file larger than
   `HERD_CONVERT_MAX_BYTES` is `conversion.too_large` without opening the storage;
   else the file is copied from `Storage.open` into a spool file (`core/spool`, at most
   that size) and converted by `conversion.bounded.convert_bounded` in a child under
   `HERD_CONVERT_CPU_SECONDS`;
3. one transaction writes the outcome only at the lease and version claimed
   (`conversion_outcome.held`), and only while not in maintenance (asked again right
   before: a conversion begun before writes nothing, its lease runs out).

Outcomes: `done`; `too_large`, `too_costly` (every failure of the child), `empty` (no
text); a failing storage (`StorageUnavailable`, a file missing, an error writing the
spool) is passing: due again after 1, 2, 4, 8 minutes, the fifth `unavailable`; any
other error of a conversion or of writing its outcome (review M5 RA3-1) is counted
against the row the same way, the fifth `conversion.error`, logged
`conversion.unexpected` with its class; the process's child slots full (`Busy`): the
lease given back, due in a minute, nothing counted. Each outcome is counted after its
commit (`herd_conversions_total`). Never a byte, a name or a text of a file in a log
(U1).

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
from collections.abc import Awaitable, Callable
from contextlib import suppress
from datetime import datetime, timedelta
from pathlib import Path
from typing import BinaryIO

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.clock import SYSTEM_CLOCK, Clock
from app.core.config import Settings, get_settings
from app.core.db import Database
from app.core.spool import spool_dir
from app.core.storage import Storage, StorageUnavailable, StoredFileMissing, get_storage
from app.modules.calendars.lease_repository import claim
from app.modules.conversion.bounded import WALL_FACTOR, Busy, TooCostly, convert_bounded
from app.modules.conversion.docling_bounded import Limits, TooLarge, convert_docling
from app.modules.conversion.docling_models import FOLDER
from app.modules.conversion.lanes import Lane
from app.modules.conversion.registry import Markdown
from app.modules.maintenance.cache import in_maintenance
from app.modules.wiki import conversion_metrics, conversion_outcome
from app.modules.wiki.conversion_models import AttachmentConversion
from app.modules.wiki.conversion_repository import ConversionRepository, ToConvert
from app.worker.round_loop import RoundLoop

logger = logging.getLogger(__name__)

AT_ONCE = 1
LEASE = timedelta(minutes=5)  # the shortest lease
LEASE_MARGIN = timedelta(seconds=60)
POLL_SECONDS = 15.0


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


Write = Callable[[AsyncSession, AttachmentConversion, datetime], Awaitable[str | None]]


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
            found = await ConversionRepository(session).to_convert(attachment_id, until, version)
        if found is None:
            return None
        try:
            return await self._settle(attachment_id, until, version, found)
        except Exception as exc:  # anything unexpected counts against the row
            logger.warning("conversion.unexpected", extra={"error": type(exc).__name__})
            return await self._write(attachment_id, until, version, _error)

    async def _settle(
        self, attachment_id: uuid.UUID, until: datetime, version: int, found: ToConvert
    ) -> str | None:
        settings = self.settings()
        if found.size > self._most(settings):
            return await self._write(attachment_id, until, version, _failed(_TOO_LARGE))
        try:
            markdown = await self._convert(found, settings)
        except TooLarge:
            return await self._write(attachment_id, until, version, _failed(_TOO_LARGE))
        except TooCostly:
            return await self._write(attachment_id, until, version, _failed(_TOO_COSTLY))
        except _Passing:
            return await self._write(attachment_id, until, version, _again)
        except Busy:
            await self._write(attachment_id, until, version, _released)
            return None
        if not markdown.text.strip():
            return await self._write(attachment_id, until, version, _failed(_EMPTY))
        return await self._write(attachment_id, until, version, _done(markdown))

    def _most(self, settings: Settings) -> int:
        docling = self.lane is Lane.DOCLING
        return settings.convert_docling_max_bytes if docling else settings.convert_max_bytes

    async def _convert(self, found: ToConvert, settings: Settings) -> Markdown:
        docling = self.lane is Lane.DOCLING
        directory = Path(tempfile.gettempdir()) if docling else spool_dir()
        try:
            directory.mkdir(parents=True, exist_ok=True)
            handle, name = tempfile.mkstemp(dir=directory)
        except OSError:
            raise _Passing from None
        path = Path(name)  # noqa: ASYNC240 - a name only, nothing is read here
        try:
            with os.fdopen(handle, "wb") as spooled:
                await self._copy(found.storage_key, spooled, self._most(settings))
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
        self, attachment_id: uuid.UUID, until: datetime, version: int, write: Write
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


_TOO_LARGE, _TOO_COSTLY, _EMPTY = "too_large", "too_costly", "empty"
_CODES = {
    _TOO_LARGE: conversion_outcome.TOO_LARGE,
    _TOO_COSTLY: conversion_outcome.TOO_COSTLY,
    _EMPTY: conversion_outcome.EMPTY,
}


def _failed(outcome: str) -> Write:
    async def write(session: AsyncSession, row: AttachmentConversion, now: datetime) -> str:
        conversion_outcome.failed(row, _CODES[outcome], now=now)
        return outcome

    return write


def _done(markdown: Markdown) -> Write:
    async def write(session: AsyncSession, row: AttachmentConversion, now: datetime) -> str:
        await conversion_outcome.done(session, row, markdown, now)
        return "done"

    return write


async def _again(session: AsyncSession, row: AttachmentConversion, now: datetime) -> str:
    return "unavailable" if conversion_outcome.again(row, now) else "retried"


async def _error(session: AsyncSession, row: AttachmentConversion, now: datetime) -> str:
    failed = conversion_outcome.again(row, now, code=conversion_outcome.ERROR)
    return "error" if failed else "retried"


async def _released(session: AsyncSession, row: AttachmentConversion, now: datetime) -> None:
    conversion_outcome.released(row, now)
    return None
