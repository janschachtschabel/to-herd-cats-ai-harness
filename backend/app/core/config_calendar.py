"""Calendar settings (plan M10 decision 22): `HERD_CALENDAR_*`, each with a default and
none required. A part of `Settings` (`config.py` inherits it); `get_settings()` stays
the one source.
"""

from pydantic import Field
from pydantic_settings import BaseSettings

MIB = 1024 * 1024


class CalendarSettings(BaseSettings):
    # The largest `.ics` file one import takes (413 `calendar.import_too_large`; API).
    calendar_import_max_bytes: int = Field(default=5 * MIB, ge=1024, le=100 * MIB)
    # CPU seconds one file may take to read: it is read in a child process under this
    # limit besides its counted budget (`calendars/ical_bounded.py`); beyond it the
    # import is 422 `calendar.import_too_costly` and keeps nothing (API).
    calendar_parse_cpu_seconds: int = Field(default=20, ge=1, le=300)
