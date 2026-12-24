"""Restoring an archive into an empty installation (plan M9 decision 6).

Under the schema lock (`schema_lock.py`, held from the check to the end) and the
backup lock (refused with `restore.backup_running` while a backup runs; no backup
starts until the restore is over): the checks
(`restore_checks.py`; with `without_secrets` the key problems are let pass), the files
(local or S3, `HERD_STORAGE`; each checked against the manifest's size and SHA-256
while written; keys already here have the same content), the database with
`pg_restore --single-transaction` (files added for it are removed again if it
fails), `alembic upgrade head` when the archive is older, and `finish_restore`. The
dump goes from the archive straight into pg_restore's stdin, so a restore needs no
scratch space. A refused restore changes nothing (`RestoreRefused`
with the codes); a failed one raises `RestoreFailed` with a code.
"""

import tarfile
from dataclasses import dataclass
from pathlib import Path

from sqlalchemy.ext.asyncio import AsyncConnection, AsyncSession

from app.core.clock import Clock
from app.core.config import Settings
from app.core.db import make_engine
from app.core.migrations import upgrade_head
from app.core.storage import Storage, StorageUnavailable, StoredContentMismatch, get_storage
from app.modules.backups.repository import hold_backup_lock, release_backup_lock
from app.ops.archive import DUMP_MEMBER, FILES_PREFIX, PREFIX, read_chunks
from app.ops.dump_toc import list_dump
from app.ops.manifest import Manifest
from app.ops.pgtools import ToolFailed, restore
from app.ops.restore_after import finish_restore
from app.ops.restore_checks import KEY_PROBLEMS, check_on
from app.ops.schema_lock import schema_lock
from app.ops.snapshot import row_counts


class RestoreRefused(Exception):  # noqa: N818 (a verdict)
    def __init__(self, problems: list[str]) -> None:
        super().__init__(", ".join(problems))
        self.problems = problems


class RestoreFailed(Exception):
    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code


@dataclass(frozen=True)
class RestoreReport:
    revision_from: str
    revision_to: str
    tables: dict[str, int]
    files: int
    missing: int = 0  # of `files`, after a replace (`replace_steps.put_back`)


async def restore_into_empty(
    settings: Settings, archive: Path, *, without_secrets: bool, clock: Clock
) -> RestoreReport:
    engine = make_engine(settings.migrate_database(), settings=settings)
    try:
        async with engine.connect() as conn, schema_lock(conn):
            if not await hold_backup_lock(conn):
                raise RestoreRefused(["restore.backup_running"])
            try:
                check = await check_on(conn, settings, archive)
                await conn.commit()
                problems = [
                    p for p in check.problems if not (without_secrets and p in KEY_PROBLEMS)
                ]
                if problems or check.manifest is None:
                    raise RestoreRefused(problems)
                return await _apply(conn, settings, archive, check.manifest, clock)
            finally:
                await release_backup_lock(conn)
    finally:
        await engine.dispose()


async def _apply(
    conn: AsyncConnection, settings: Settings, archive: Path, manifest: Manifest, clock: Clock
) -> RestoreReport:
    storage = get_storage(settings)
    added = await restore_files(storage, archive, manifest)
    try:
        await _restore_database(settings, archive)
    except BaseException:
        await remove_files(storage, added)
        raise
    await conn.begin()  # one transaction for the whole run, as a replace (R16-1)
    await conn.run_sync(upgrade_head)
    await conn.commit()
    revision_to = ",".join(sorted(await heads(conn)))
    async with AsyncSession(bind=conn, expire_on_commit=False) as session:
        await finish_restore(
            session,
            archive_name=archive.name,
            archive_created_at=manifest.created(),
            revision_from=manifest.alembic_revision,
            revision_to=revision_to,
            clock=clock,
        )
        await session.commit()
    tables = await row_counts(conn)
    await conn.commit()
    return RestoreReport(manifest.alembic_revision, revision_to, tables, len(file_keys(manifest)))


async def heads(conn: AsyncConnection) -> list[str]:
    from sqlalchemy import text  # noqa: PLC0415

    return list((await conn.scalars(text("SELECT version_num FROM alembic_version"))).all())


async def restore_files(storage: Storage, archive: Path, manifest: Manifest) -> list[str]:
    """Write the archive's files that are not here yet, each checked against its size
    and SHA-256 by the storage while written; the keys written (none of them stays
    when one fails)."""
    added: list[str] = []
    try:
        await put_missing(storage, archive, manifest, added)
    except StoredContentMismatch:
        await remove_files(storage, added)
        raise RestoreFailed("archive.member_checksum") from None
    except StorageUnavailable:
        await remove_files(storage, added)
        raise RestoreFailed("restore.storage_unavailable") from None
    except BaseException:
        await remove_files(storage, added)
        raise
    return added


async def put_missing(
    storage: Storage, archive: Path, manifest: Manifest, added: list[str]
) -> None:
    """Write the archive's files the storage lacks; each key goes into `added` before
    its file is written."""
    with tarfile.open(archive, "r:") as tar:
        for key in file_keys(manifest):
            await put_file(storage, tar, manifest, key, added)


def file_keys(manifest: Manifest) -> list[str]:
    names = manifest.members
    return [name.removeprefix(FILES_PREFIX) for name in names if name.startswith(FILES_PREFIX)]


async def put_file(
    storage: Storage, tar: tarfile.TarFile, manifest: Manifest, key: str, added: list[str]
) -> None:
    if await storage.exists(key):
        return  # the same content (checked)
    name = FILES_PREFIX + key
    handle = tar.extractfile(PREFIX + name)
    if handle is None:
        raise RestoreFailed("archive.member_missing")
    added.append(key)
    member = manifest.members[name]
    await storage.put(key, read_chunks(handle), size=member["size"], sha256=member["sha256"])


async def remove_files(storage: Storage, keys: list[str]) -> None:
    """Take back the files a failed restore added (best effort: a store that fails
    now leaves them, unused, for a later restore to find with the same content)."""
    for key in keys:
        try:
            await storage.delete(key)
        except StorageUnavailable:
            return


async def _restore_database(settings: Settings, archive: Path) -> None:
    """The archive's dump straight from the tar member into pg_restore: no scratch
    file (no /tmp, no second copy on disk). An archive that changed after the checks
    (a member cut off, the file gone) fails with an `archive.*` code; pg_restore
    never commits half of a dump."""
    try:
        with tarfile.open(archive, "r:") as tar:
            handle = tar.extractfile(PREFIX + DUMP_MEMBER)
            if handle is None:
                raise RestoreFailed("archive.member_missing")
            listing = await list_dump(read_chunks(handle))
            await restore(settings, listing.dump, use_list=listing.use_list)
    except ToolFailed as failed:
        raise RestoreFailed(failed.code) from None
    except KeyError:
        raise RestoreFailed("archive.member_missing") from None
    except (tarfile.TarError, EOFError):
        raise RestoreFailed("archive.truncated") from None
    except OSError:
        raise RestoreFailed("archive.unreadable") from None
