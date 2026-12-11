"""Google's event ids (plan M10 decision 14, I13; Calendar API v3 `Event.id`: characters
of base32hex, `a`–`v` and digits, 5 to 1,024 of them, unique per calendar; a deleted
id is never taken again).

- `event_id`: an event made here is sent under its id in hex and its generation (the
  engine forms it before the first send, `CalendarEventLink.remote_id_for`: one rule),
  so a second attempt meets the same id and nothing is made twice.
- `instance_id`: an occurrence of a series has no id of its own here; Google names it
  `<series id>_<original start>`, the start in UTC (`YYYYMMDDTHHMMSSZ`), an all-day
  one by its date (`YYYYMMDD`). An override is written to that instance.
"""

import uuid
from datetime import UTC, date, datetime

from app.modules.calendars.sync.models import CalendarEventLink


def event_id(event: uuid.UUID, generation: int) -> str:
    if generation < 0:
        raise ValueError("a generation counts from 0")
    return CalendarEventLink.remote_id_for(event, generation)


def instance_id(master_remote_id: str, original_start: date | datetime) -> str:
    """The id of the occurrence starting at `original_start` (an instant; an all-day
    one: its date)."""
    if isinstance(original_start, datetime):
        if original_start.tzinfo is None:
            raise ValueError("an occurrence is named by its instant")
        stamp = original_start.astimezone(UTC).strftime("%Y%m%dT%H%M%SZ")
    else:
        stamp = original_start.strftime("%Y%m%d")
    return f"{master_remote_id}_{stamp}"
