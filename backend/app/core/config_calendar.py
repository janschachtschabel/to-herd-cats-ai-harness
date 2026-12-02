"""Calendar settings (plan M10 decision 22): `HERD_CALENDAR_*`, each with a default and
none required. A part of `Settings` (`config.py` inherits it); `get_settings()` stays
the one source.
"""

from typing import Self

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings

MIB = 1024 * 1024


class CalendarSettings(BaseSettings):
    # The largest `.ics` file one import takes (413 `calendar.import_too_large`), and
    # the most a subscription's answer may hold once unpacked (`calendar_sub.too_large`;
    # API and worker).
    calendar_import_max_bytes: int = Field(default=5 * MIB, ge=1024, le=100 * MIB)
    # CPU seconds one file may take to read: it is read in a child process under this
    # limit besides its counted budget (`calendars/ical_bounded.py`); beyond it the
    # import is 422 `calendar.import_too_costly` and keeps nothing (API and worker).
    calendar_parse_cpu_seconds: int = Field(default=20, ge=1, le=300)
    # Calendar servers and subscription hosts inside the company network: host names
    # or private networks (CIDR), comma separated, that a subscription's address may
    # reach (`core/egress_allowance.py`); empty: public addresses only. Set in the
    # environment alone, never through the API (API and worker).
    calendar_allowed_hosts: str = ""
    # Minutes between two fetches of one subscription (plan M10 decision 11; worker).
    calendar_subscription_minutes: int = Field(default=60, ge=15, le=1440)
    # Minutes between two syncs of one linked calendar account (plan M10 decision 13;
    # a change made here goes out at once; worker).
    calendar_sync_minutes: int = Field(default=5, ge=1, le=1440)

    @model_validator(mode="after")
    def _calendar_allowed_hosts_parse(self) -> Self:
        from app.core.egress_allowance import parse_allowance  # noqa: PLC0415 (light start)

        parse_allowance(self.calendar_allowed_hosts, "HERD_CALENDAR_ALLOWED_HOSTS")
        return self
