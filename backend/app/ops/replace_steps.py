"""The swap step of a replace and what follows when it does not end well
(`replace.py` points 4; review M9b F1, F4, F5).

- `swap`: the archive's dump into the database (`swap.py`); an archive that changed
  after the checks fails with an `archive.*` code.
- `failed`: the swap rolled back (or never began): the old state is whole, so
  maintenance ends and `backup.restore_failed` is audited.
- `uncertain`: the database may hold neither state whole (`restore.swap_broken`,
  `restore.swap_unknown`): maintenance is turned on again and the attempt audited, both
  as far as the database still allows (the processes keep maintenance on while they
  cannot read it); nothing claims the old state.
- `old_files`: the files the old state knows, read once maintenance holds: its
  attachments', and those buried and waiting for their grace, which only the old state's
  tombstones name (audit AU3-4).
- `put_back`: after the swap the archive's files are looked at once more: a cleanup under
  way when maintenance began may have removed one that was there when they were compared
  (audit AU3-1; the swap waited for its transaction, so none removes any now). A file the
  store refuses keeps no other from being put back; those missing then are named in the
  log and counted in the audit and the report (audit AU8).
"""

import logging
import tarfile
import uuid
from dataclasses import dataclass
from pathlib import Path

from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncSession

from app.core.clock import Clock
from app.core.config import Settings
from app.core.db import make_engine
from app.core.storage import Storage
from app.core.storage_tombstone_repository import TombstoneRepository
from app.modules.audit.recorder import record_system
from app.modules.backup_drive.models import BackupDrive, DriveState
from app.modules.backup_drive.restored import Running
from app.modules.maintenance.repository import stay_on, stay_on_sql
from app.modules.maintenance.service import MaintenanceService
from app.modules.wiki.attachments_repository import stored_keys
from app.ops.archive import DUMP_MEMBER, PREFIX, read_chunks
from app.ops.manifest import Manifest
from app.ops.pgtools import ToolFailed
from app.ops.restore import RestoreFailed, file_keys, put_file
from app.ops.swap import SwapCommitted, SwapUncertain, swap_database

logger = logging.getLogger(__name__)

GIVE_UP_AFTER = 5
KEYS_LOGGED = 100  # a key names an organisation and a hash, never a file name


@dataclass(frozen=True)
class Plan:
    settings: Settings
    archive: Path
    manifest: Manifest
    org_id: uuid.UUID
    clock: Clock
    via: str


async def old_files(conn: AsyncConnection) -> set[str]:
    async with AsyncSession(bind=conn) as session:
        keys = await TombstoneRepository(session).keys() | await stored_keys(session)
        await session.commit()
    return keys


async def drive_running(conn: AsyncConnection) -> Running | None:
    """This installation's copies in Google Drive as they stand (`backup_drive/restored.py`);
    None where they were never set up, or in a database from before there were some."""
    known = await conn.scalar(text("SELECT to_regclass('public.backup_drive')"))
    found = None
    if known is not None:
        asked = select(BackupDrive.source_id, BackupDrive.connector_id, BackupDrive.state)
        found = (await conn.execute(asked)).first()
    await conn.commit()
    if found is None:
        return None
    return Running(found[0], active=found[1] is not None and found[2] == DriveState.ACTIVE)


async def put_back(plan: Plan, storage: Storage) -> int:
    """How many of the archive's files are missing afterwards, or could not be looked at.
    Never fails the replace, whose database is already the archive's. After `GIVE_UP_AFTER`
    failures in a row the store is not asked for the rest: maintenance waits for this."""
    keys = file_keys(plan.manifest)
    added: list[str] = []
    missing: list[str] = []
    errors: set[str] = set()
    try:
        with tarfile.open(plan.archive, "r:") as tar:
            failures = 0
            for at, key in enumerate(keys):
                try:
                    await put_file(storage, tar, plan.manifest, key, added)
                    failures = 0
                except Exception as exc:
                    missing.append(key)
                    errors.add(type(exc).__name__)
                    failures += 1
                if failures == GIVE_UP_AFTER:
                    missing += keys[at + 1 :]
                    break
    except (OSError, tarfile.TarError) as exc:  # the archive itself went
        missing, errors = keys, {type(exc).__name__}
    back = len(set(added) - set(missing))
    if back:
        logger.warning("backup.restore_files_put_back", extra={"count": back})
    if missing:
        logger.warning(
            "backup.restore_files_missing",
            extra={
                "count": len(missing),
                "keys": missing[:KEYS_LOGGED],
                "errors": sorted(errors),
            },
        )
    return len(missing)


async def swap(plan: Plan) -> None:
    """Like `restore._restore_database`: an archive that changed after the checks
    fails with an `archive.*` code, and the swap never commits half of a dump."""
    try:
        with tarfile.open(plan.archive, "r:") as tar:
            handle = tar.extractfile(PREFIX + DUMP_MEMBER)
            if handle is None:
                raise RestoreFailed("archive.member_missing")
            await swap_database(
                plan.settings, read_chunks(handle), tail_sql=stay_on_sql(plan.clock.now())
            )
    except (SwapCommitted, SwapUncertain):
        raise  # not a failure that left the old state: `_replace` tells them apart
    except ToolFailed as failed:
        raise RestoreFailed(failed.code) from None
    except KeyError:
        raise RestoreFailed("archive.member_missing") from None
    except (tarfile.TarError, EOFError):
        raise RestoreFailed("archive.truncated") from None
    except OSError:
        raise RestoreFailed("archive.unreadable") from None


async def uncertain(plan: Plan, code: str) -> None:
    """The swap ended and the database may hold neither state whole (review M9b F1):
    maintenance on again and the attempt audited, both as far as the database still
    allows (the processes keep maintenance on while they cannot read it)."""
    logger.warning("backup.restore_uncertain", extra={"code": code})
    engine = make_engine(plan.settings.migrate_database(), settings=plan.settings)
    try:
        async with engine.connect() as conn:
            await stay_on(conn, plan.clock.now())
            await conn.commit()
            async with AsyncSession(bind=conn) as session:
                details = {"archive": plan.archive.name, "code": code, "via": plan.via}
                await record_system(
                    session, plan.org_id, "backup.restore_failed", "organization", plan.org_id,
                    details,
                )  # fmt: skip
                await session.commit()
    except Exception as exc:
        logger.warning("backup.restore_uncertain_unrecorded", extra={"error": type(exc).__name__})
    finally:
        await engine.dispose()


async def failed(conn: AsyncConnection, plan: Plan, code: str) -> None:
    """The old state, whole: maintenance off and the attempt audited."""
    await conn.rollback()
    async with AsyncSession(bind=conn) as session:
        await MaintenanceService(session).end(plan.org_id, via=plan.via)
        details = {"archive": plan.archive.name, "code": code, "via": plan.via}
        await record_system(
            session, plan.org_id, "backup.restore_failed", "organization", plan.org_id, details
        )
        await session.commit()
