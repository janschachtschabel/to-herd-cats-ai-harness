"""Drive settings (plan M11 decisions 10 and 26): `HERD_DRIVE_*`, each with a default and
none required (never `HERD_AI_`). A part of `Settings` (`config.py` inherits it);
`get_settings()` stays the one source.
"""

from pydantic import Field
from pydantic_settings import BaseSettings

MIB = 1024 * 1024


class DriveSettings(BaseSettings):
    # The most of a Drive file read to take it over as a page (`drive/takeover.py`:
    # Google's export or the file's bytes, counted after unpacking); a larger one
    # answers 413 `drive.file_too_large` (API; task 17's agents read with it too).
    drive_read_max_bytes: int = Field(default=5 * MIB, ge=64 * 1024, le=25 * MIB)
    # The most Drive tool calls one agent run sends to Google (`search_drive`,
    # `read_drive_file`; plan M11 decision 21): more answer `drive.reads_exhausted`
    # (API and worker; Compose and chart in task 21).
    drive_max_reads_per_run: int = Field(default=30, ge=1, le=1000)
