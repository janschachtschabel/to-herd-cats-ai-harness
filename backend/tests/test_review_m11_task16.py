"""Review of M11 Task 16 and the R15a fixes: proofs (each fails until fixed)."""

import subprocess
from pathlib import Path
from typing import Any

from sqlalchemy import event, text
from sqlalchemy.engine import Engine

from app.core.db import make_engine
from app.ops.backup import write_archive
from app.ops.replace import replace_running
from scripts.check_migrations import ALEMBIC, released_revision
from tests.factories_restore import AT, Target, make_archive, source_settings
from tests.real_db import RealDb
from tests.replace_helpers import NAME, running
from tests.support.clock import SettableClock
from tests.test_restore_apply import _scratch, _upgrade_to

# What every process reads (`maintenance/cache.py`): a table without an active row
# is "not in maintenance"; no table keeps what the process knew (on).
# Asked lazily (`query_to_xml`), so a table not yet visible to the other session is
# "f" rather than a parse error.
SERVING = (
    "SELECT CASE WHEN to_regclass('public.maintenance') IS NULL THEN false"
    " ELSE (xpath('/row/n/text()', query_to_xml("
    "'SELECT count(*) AS n FROM maintenance WHERE active', false, true, '')))[1]::text = '0'"
    " END"
)


async def test_replacing_with_a_released_archive_stays_in_maintenance_while_it_migrates(
    real_db: RealDb, target: Target, tmp_path: Path, data_dir: Path
) -> None:
    """R16-1: a 1.0.0 archive has no maintenance table; `replace._finish` promises the
    migration and "maintenance on" in one transaction (replace.py, point 5). Since
    `c2e8a4f6b9d3` commits inside the migration run (its autocommit block), the table
    exists without an active row while the checks are validated and the index is
    built: every process leaves maintenance and serves a half-migrated database whose
    people are not yet signed out."""
    released = released_revision(ALEMBIC / "RELEASED")
    assert released is not None
    await running(target, await make_archive(source_settings(tmp_path, data_dir)))
    async with _scratch(target, "released") as url:
        engine = make_engine(url)
        async with engine.begin() as conn:
            await conn.run_sync(lambda c: _upgrade_to(c, released))
            await conn.execute(
                text(f"INSERT INTO organization (id, name) VALUES (gen_random_uuid(), '{NAME}')")
            )
        await engine.dispose()
        archive = tmp_path / "released.tar"
        settings = source_settings(tmp_path, data_dir).model_copy(update={"database_url": url})
        await write_archive(settings, archive, AT)
    seen: list[str] = []
    dsn = target.settings.database().set(drivername="postgresql")

    def look(conn: Any, cursor: Any, statement: str, *rest: Any) -> None:
        if statement.startswith("CREATE INDEX") and "ix_message_search_text" in statement:
            asked = subprocess.run(  # noqa: S603, ASYNC221 (another session's view)
                ["psql", dsn.render_as_string(hide_password=False), "-Atc", SERVING],  # noqa: S607
                capture_output=True,
                text=True,
                check=True,
            )
            seen.append(asked.stdout.strip())

    event.listen(Engine, "before_cursor_execute", look)
    try:
        await replace_running(
            target.settings,
            archive,
            confirm=NAME,
            without_secrets=False,
            clock=SettableClock(AT),
            drain_seconds=0,
        )
    finally:
        event.remove(Engine, "before_cursor_execute", look)
    # "f": no table yet (uncommitted) or an active row; "t": the processes would serve.
    assert seen == ["f"]
