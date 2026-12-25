"""Gauges of the copies in Google Drive, read by every worker beside the backups' own
(`backups/metrics.py`), registered by the first worker of a process:

- `herd_backup_drive_last_success_timestamp_seconds`: the last copy (0: none yet);
- `herd_backup_drive_failing`: connections whose copies no longer get through (five
  failures in a row, or no access); alert HerdBackupDriveFailing.
"""

from prometheus_client import Gauge

from app.core.db import Database
from app.core.metrics import REGISTRY
from app.modules.backup_drive.repository import BackupDriveRepository

_gauges: tuple[Gauge, Gauge] | None = None


def backup_drive_gauges() -> tuple[Gauge, Gauge]:
    global _gauges  # noqa: PLW0603 -- one registration per process
    if _gauges is None:
        _gauges = (
            Gauge(
                "herd_backup_drive_last_success_timestamp_seconds",
                "When a backup was last copied to Google Drive (0: none yet).",
                registry=REGISTRY,
                multiprocess_mode="livemax",
            ),
            Gauge(
                "herd_backup_drive_failing",
                "Google Drive connections whose backup copies no longer get through.",
                registry=REGISTRY,
                multiprocess_mode="livemax",
            ),
        )
    return _gauges


async def update_backup_drive_gauges(database: Database) -> None:
    async with database.session_factory() as session:
        copied_at, failing = await BackupDriveRepository(session).standing()
    last, bad = backup_drive_gauges()
    last.set(copied_at.timestamp() if copied_at is not None else 0.0)
    bad.set(failing)
