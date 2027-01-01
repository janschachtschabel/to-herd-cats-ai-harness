"""Days and times as a spreadsheet counts them."""

import re
from datetime import date, datetime

DAY = re.compile(r"\d{4}-\d\d-\d\d", re.ASCII)
MOMENT = re.compile(r"\d{4}-\d\d-\d\d[T ]\d\d:\d\d(:\d\d)?", re.ASCII)
_EPOCH = datetime(1899, 12, 30)
FIRST = date(1900, 3, 1)  # before it Excel counts a day that never was


def counted(moment: datetime) -> float:
    passed = moment - _EPOCH
    return passed.days + passed.seconds / 86_400


def read(written: str) -> float | None:
    """A day or a moment as it is written for a cell, or None."""
    if not (DAY.fullmatch(written) or MOMENT.fullmatch(written)):
        return None
    try:
        moment = datetime.fromisoformat(written)
    except ValueError:
        return None
    return counted(moment) if moment.date() >= FIRST else None
