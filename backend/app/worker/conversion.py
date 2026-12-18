"""The conversion of attachments to Markdown (plan M5 rest, decisions 6 and 7, task 3): a
loop of its own in the worker (roles `worker` and `all`), beside the due loop.

A round claims up to `AT_ONCE` due rows (`lease_repository.claim`: `SKIP LOCKED`,
leased for `LEASE`, committed at once; `AttachmentConversion.due`: queued and its
time come) and converts them at the same time, each in three steps:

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
spool) is passing: due again after 1, 2, 4, 8 minutes, the fifth `unavailable`; the
process's child slots full (`Busy`): the lease given back, due in a minute, nothing
counted. Each outcome is counted after its commit (`herd_conversions_total`). Never a
byte, a name or a text of a file in a log (U1): failures log their class only.

The outbox's NOTIFY wakes the loop (`wake`, set by `Worker._woken`: an upload commits
with `attachment.uploaded`); otherwise it looks every `POLL_SECONDS`. At most
`AT_ONCE` + 1 database connections at a time, none while a child converts.
"""

import asyncio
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
from app.modules.conversion.bounded import Busy, TooCostly, convert_bounded
from app.modules.conversion.registry import Markdown
from app.modules.maintenance.cache import in_maintenance
from app.modules.wiki import conversion_metrics, conversion_outcome
from app.modules.wiki.conversion_models import AttachmentConversion
from app.modules.wiki.conversion_repository import ConversionRepository, ToConvert
from app.worker.round_loop import RoundLoop

AT_ONCE = 2
LEASE = timedelta(minutes=5)
POLL_SECONDS = 15.0


class _Passing(Exception):
    """The storage or the spool failed: worth another attempt later."""


class _TooLarge(Exception):
    """The stored file turned out larger than the limit."""


Write = Callable[[AttachmentConversion, datetime], str | None]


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
    ) -> None:
        self.database = database
        self.clock = clock
        self.paused = paused
        self.settings = settings
        self.storage = storage
        self.wake: asyncio.Event = asyncio.Event()

    async def round(self) -> bool:
        """Claim and convert due rows; whether more may be due."""
        if self.paused():
            return False
        async with self.database.session_factory() as session, session.begin():
            claimed = await claim(
                session, AttachmentConversion, now=self.clock.now(), lease=LEASE, limit=AT_ONCE
            )
        outcomes = await asyncio.gather(
            *(self.one(row_id, until, version) for row_id, until, version in claimed),
            return_exceptions=True,
        )
        for outcome in outcomes:
            if isinstance(outcome, str):
                conversion_metrics.converted(outcome)
        errors = [o for o in outcomes if isinstance(o, BaseException)]
        if errors:  # the row heals when its lease runs out
            raise errors[0]
        return len(claimed) == AT_ONCE

    async def one(self, attachment_id: uuid.UUID, until: datetime, version: int) -> str | None:
        """Convert one claimed row; the outcome written (None: nothing written)."""
        async with self.database.session_factory() as session, session.begin():
            found = await ConversionRepository(session).to_convert(attachment_id, until, version)
        if found is None:
            return None
        settings = self.settings()
        if found.size > settings.convert_max_bytes:
            return await self._write(attachment_id, until, version, _failed(_TOO_LARGE))
        try:
            markdown = await self._convert(found, settings)
        except _TooLarge:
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

    async def _convert(self, found: ToConvert, settings: Settings) -> Markdown:
        limit = settings.convert_max_bytes
        directory = spool_dir()
        try:
            directory.mkdir(parents=True, exist_ok=True)
            handle, name = tempfile.mkstemp(dir=directory)
        except OSError:
            raise _Passing from None
        path = Path(name)  # noqa: ASYNC240 - a name only, nothing is read here
        try:
            with os.fdopen(handle, "wb") as spooled:
                await self._copy(found.storage_key, spooled, limit)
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
                    raise _TooLarge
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
            outcome = write(row, now)
            await session.flush()
        return outcome


_TOO_LARGE, _TOO_COSTLY, _EMPTY = "too_large", "too_costly", "empty"
_CODES = {
    _TOO_LARGE: conversion_outcome.TOO_LARGE,
    _TOO_COSTLY: conversion_outcome.TOO_COSTLY,
    _EMPTY: conversion_outcome.EMPTY,
}


def _failed(outcome: str) -> Write:
    def write(row: AttachmentConversion, now: datetime) -> str:
        conversion_outcome.failed(row, _CODES[outcome])
        return outcome

    return write


def _done(markdown: Markdown) -> Write:
    def write(row: AttachmentConversion, now: datetime) -> str:
        conversion_outcome.done(row, markdown, now)
        return "done"

    return write


def _again(row: AttachmentConversion, now: datetime) -> str:
    return "unavailable" if conversion_outcome.again(row, now) else "retried"


def _released(row: AttachmentConversion, now: datetime) -> None:
    conversion_outcome.released(row, now)
    return None
