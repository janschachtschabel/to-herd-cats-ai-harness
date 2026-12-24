"""Audit AU3-4: files already buried when a replace begins. It fails at 0126f891."""

import hashlib
from pathlib import Path

from sqlalchemy import select

from app.core.storage_tombstones import StorageTombstone
from app.modules.wiki.attachments import storage_key
from app.ops.replace import replace_running
from tests.factories_restore import AT, Target, make_archive, source_settings
from tests.real_db import RealDb
from tests.replace_helpers import NAME, rows, running, sql
from tests.support.clock import SettableClock
from tests.test_wiki_attachment_commit import PNG


async def test_au3_4_a_replace_keeps_the_tombstones_of_files_already_deleted(
    real_db: RealDb, target: Target, tmp_path: Path, data_dir: Path
) -> None:
    """An attachment deleted an hour before the replace: its file waits for the grace
    in the old state and is not the archive's; something must still remove it."""
    archive = await make_archive(source_settings(tmp_path, data_dir))
    await running(target, archive)
    key = storage_key(real_db.org_id, hashlib.sha256(PNG).hexdigest())  # type: ignore[arg-type]
    file = target.settings.data_dir / key
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_bytes(PNG)
    await sql(
        target.settings,
        "INSERT INTO storage_tombstone (id, org_id, storage_key, buried_at)"
        f" SELECT gen_random_uuid(), id, '{key}', now() FROM organization",
    )
    await replace_running(
        target.settings,
        archive,
        confirm=NAME,
        without_secrets=False,
        clock=SettableClock(AT),
        drain_seconds=0,
    )
    assert key in target.files()  # still there
    assert await rows(target.settings, select(StorageTombstone.storage_key)) == [(key,)]
