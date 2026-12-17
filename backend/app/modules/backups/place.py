"""Whether this process can make a backup (review RM-3): `HERD_BACKUP_DIR` names a
directory that is there and that this process may write into. Its default `/backups`
is not mounted everywhere (the chart's ReadWriteOnce claim reaches neither API nor
worker), so the setting alone says nothing. The demo's load and the system page ask
this one function."""

import os

from app.core.config import Settings


def backup_possible(settings: Settings) -> bool:
    path = settings.backup_dir
    try:
        return path.is_dir() and os.access(path, os.W_OK | os.X_OK)
    except OSError:
        return False
