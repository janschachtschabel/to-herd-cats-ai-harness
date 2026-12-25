"""The copies of the backups in Google Drive (plan backup nach Google Drive): a loop of
its own in the worker, beside the one that makes the backups.

A round claims one due row (`calendars/lease_repository.claim`), leased for
`working.LEASE` and renewed before every piece, and does one thing:

- the copy an owner asked back (`fetching.fetch`), which goes before anything else;
- else the newest backup not copied yet (`copying.copy`), then the old copies cleared
  (`copying.clear`; its failure is only logged, the next copy tries again).

No transaction and no pooled connection is open while Google answers; every write is
fenced (`working.Work`). A copy that fails is tried again with a growing pause, a fetch
is not. A refused access, or a key and tokens under another HERD_SECRET_KEY, ends it
until an owner connects again; she is told once. When the worker stops in good order the
lease goes back at once: the next one begins the copy anew.

Logged: codes, class names and the row's id, never a name, an address or a key.
"""

import asyncio
import logging
import uuid
from collections.abc import Callable
from contextlib import suppress
from datetime import datetime
from pathlib import Path

from app.core.clock import SYSTEM_CLOCK, Clock
from app.core.config import Settings, get_settings
from app.core.db import Database
from app.core.google_transport import GoogleError, NotAuthorized, Throttled
from app.modules.backup_drive import copying, keys, notices
from app.modules.backup_drive.access import access_of
from app.modules.backup_drive.fetching import fetch
from app.modules.backup_drive.models import BackupDrive
from app.modules.backup_drive.repository import BackupDriveRepository
from app.modules.backup_drive.working import LEASE, Failed, Lost, Work
from app.modules.backups.archives import remove
from app.modules.backups.place import backup_possible
from app.modules.calendars.lease_repository import claim
from app.modules.maintenance.cache import in_maintenance
from app.worker.round_loop import RoundLoop

logger = logging.getLogger(__name__)

STOP_SECONDS = 5.0
KEY_UNREADABLE = "backup_drive.key_unreadable"
DISK = "backup_drive.disk"
NO_DIRECTORY = "backup_drive.no_directory"
UNEXPECTED = "backup_drive.failed"


class BackupDriveLoop(RoundLoop):
    poll_seconds = 15.0
    failed_event = "backup_drive.round_failed"

    def __init__(
        self,
        database: Database,
        *,
        clock: Clock = SYSTEM_CLOCK,
        paused: Callable[[], bool] = in_maintenance,
        settings: Callable[[], Settings] = get_settings,
    ) -> None:
        self.database = database
        self.clock = clock
        self.paused = paused
        self.settings = settings

    async def round(self) -> bool:
        if self.paused():
            return False
        async with self.database.session_factory() as session, session.begin():
            claimed = await claim(session, BackupDrive, now=self.clock.now(), lease=LEASE, limit=1)
        for drive_id, lease, _ in claimed:
            with suppress(Lost):
                await self._one(drive_id, lease)
        return bool(claimed)

    async def _one(self, drive_id: uuid.UUID, lease: datetime) -> None:
        async with self.database.session_factory() as session, session.begin():
            drive = await BackupDriveRepository(session).claimed(drive_id)
            if drive is None or drive.leased_until != lease or drive.connector_id is None:
                return
            session.expunge(drive)
            org_id, connector_id, version = drive.org_id, drive.connector_id, drive.version
            key = keys.key_of(drive.fetch_key_ref or drive.key_ref)
            try:
                access = await access_of(session, drive)
            except GoogleError as failure:
                await notices.refused(session, org_id, connector_id, failure.code, version)
                return
            if key is None:
                await notices.refused(session, org_id, connector_id, KEY_UNREADABLE, version)
                return
        if access is None:
            return
        settings = self.settings()
        work = Work(
            self.database,
            self.clock,
            self.paused,
            settings.backup_dir if backup_possible(settings) else None,
            drive_id,
            org_id,
            connector_id,
            access,
            lease,
            version,
        )
        try:
            if drive.fetch_id is not None:
                await self._fetch(work, drive.fetch_id, key)
            else:
                await self._copy(work, drive, key)
        except NotAuthorized as refused:
            await work.refused(refused.code)
        except asyncio.CancelledError:
            with suppress(Exception):
                async with asyncio.timeout(STOP_SECONDS):
                    await work.write(doing=None, leased_until=None)
            raise

    async def _fetch(self, work: Work, file_id: str, key: bytes) -> None:
        code: str | None = None
        path: Path | None = None
        try:
            if work.directory is None:
                raise Failed(NO_DIRECTORY)
            path = await fetch(work, work.directory, file_id, key)
        except (Lost, NotAuthorized):
            raise
        except (Failed, GoogleError) as failure:
            code = failure.code
        except Exception as exc:
            code = self._unexpected(work, exc)
        if code is not None:
            self._log("backup_drive.fetch_failed", work, code)
        try:
            await work.fetched(code)
        except Lost:  # another worker's now, which brings it back itself
            if path is not None:
                await asyncio.to_thread(remove, path)
            raise

    async def _copy(self, work: Work, drive: BackupDrive, key: bytes) -> None:
        wait = None
        try:
            if work.directory is None:
                raise Failed(NO_DIRECTORY)
            made = await self._newest(work, work.directory, drive, key)
        except (Lost, NotAuthorized):
            raise
        except (Failed, GoogleError) as failure:
            code = failure.code
            wait = failure.retry_after if isinstance(failure, Throttled) else None
        except OSError:  # the archive went meanwhile, or does not read
            code = DISK
        except Exception as exc:
            code = self._unexpected(work, exc)
        else:
            if made is not None:
                await self._clear(work, drive, made)
            await work.rest()
            return
        self._log("backup_drive.copy_failed", work, code)
        await work.copy_failed(drive.failures, code, wait)

    async def _newest(
        self, work: Work, directory: Path, drive: BackupDrive, key: bytes
    ) -> str | None:
        now, last = self.clock.now(), drive.archive_at
        archive = await asyncio.to_thread(copying.newest, directory, now)
        if last is not None and last > now + copying.AHEAD:
            last = None  # copied while the clock ran ahead
        if archive is None or (last and archive.created_at <= last):
            return None
        plan = copying.Plan(archive, drive.folder_id, key, drive.source_id)
        return await copying.copy(work, directory, plan)

    async def _clear(self, work: Work, drive: BackupDrive, made_id: str) -> None:
        async with self.database.session_factory() as session:
            now = await BackupDriveRepository(session).claimed(drive.id)
        if now is None:
            return
        try:
            await copying.clear(work, made_id, (drive.key_id, drive.source_id), now.keep)
        except NotAuthorized:
            raise
        except GoogleError as failure:
            self._log("backup_drive.clear_failed", work, failure.code)

    def _unexpected(self, work: Work, exc: Exception) -> str:
        extra = {"drive_id": str(work.drive_id), "error": type(exc).__name__}
        logger.error("backup_drive.unexpected", extra=extra)
        return UNEXPECTED

    def _log(self, event: str, work: Work, code: str) -> None:
        logger.warning(event, extra={"drive_id": str(work.drive_id), "code": code})
