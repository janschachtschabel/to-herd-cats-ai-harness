"""One whole backup run (plan M9 decision 7): `python -m app.ops backup run` (the
chart's CronJob) and each term of `backup schedule` (the compose service).

Archive → read back and checked (`create_backup`) → only for a good one: retention on
the volume (sparing the archive made before the demo's load, review G3-1; none when
that cannot be read, re-check RC-G3), then
offsite with restic, its outcome recorded on the run. A failed backup deletes nothing.
The exit status is 0 only when the backup and (if on) the offsite push worked; the run
row says which part failed. An owner's request (plan M9 task 13, `run_id`) runs the
same way, in a worker (`modules/backups/jobs.py`).
"""

import logging
import uuid
from dataclasses import dataclass
from pathlib import Path

from sqlalchemy.ext.asyncio import AsyncEngine, async_sessionmaker

from app.core.clock import Clock
from app.core.config import Settings
from app.core.db import make_engine
from app.demo.repository import demo_archives
from app.modules.backups.live import tell_managers
from app.modules.backups.models import BackupState, BackupTrigger, OffsiteState
from app.modules.backups.repository import BackupRunRepository
from app.ops.backup import create_backup
from app.ops.offsite import push_offsite
from app.ops.retention import KeepRule, apply_retention

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class RunOutcome:
    state: BackupState
    archive: Path | None
    offsite: OffsiteState
    error_code: str | None


def keep_rule(settings: Settings) -> KeepRule:
    return KeepRule(
        settings.backup_keep_daily, settings.backup_keep_weekly, settings.backup_keep_monthly
    )


async def run_backup(
    settings: Settings, clock: Clock, *, trigger: BackupTrigger, run_id: uuid.UUID | None = None
) -> RunOutcome:
    outcome = await create_backup(settings, trigger=trigger, clock=clock, run_id=run_id)
    if outcome.state != BackupState.OK or outcome.archive is None or outcome.run_id is None:
        return RunOutcome(outcome.state, None, OffsiteState.OFF, outcome.error_code)
    rule = keep_rule(settings)
    engine = make_engine(settings.migrate_database(), settings=settings)
    try:
        spared = await _spared(engine)
        if spared is not None:
            apply_retention(settings.backup_dir, rule, spared)
        offsite = await push_offsite(settings, outcome.archive, rule, clock)
        async with async_sessionmaker(engine)() as session, session.begin():
            runs = BackupRunRepository(session)
            await runs.set_offsite(outcome.run_id, offsite)
            run = await runs.get(outcome.run_id)
            if run is not None:
                await tell_managers(session, run.org_id, run.id)
    finally:
        await engine.dispose()
    return RunOutcome(outcome.state, outcome.archive, offsite, None)


async def _spared(engine: AsyncEngine) -> set[str] | None:
    """The demo's way back (review G3-1), or None when it cannot be read (a blip, a
    database not yet migrated): then the local retention deletes nothing this time,
    and the offsite push still runs (re-check RC-G3)."""
    try:
        async with async_sessionmaker(engine)() as session:
            return await demo_archives(session)
    except Exception as error:  # noqa: BLE001 - any failure: keep every archive
        logger.warning("backup.retention_skipped", extra={"error": type(error).__name__})
        return None
