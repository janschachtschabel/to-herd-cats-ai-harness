"""Free/busy and free slots as the API speaks them (plan M10 task 5): answers carry
instants alone (and the person each busy list belongs to, as asked), never an event's
id, title, calendar or space (`tests/test_freebusy.py` checks these schemas)."""

import uuid
from datetime import datetime, time
from typing import Annotated

from pydantic import (
    AwareDatetime,
    BaseModel,
    ConfigDict,
    Field,
    NaiveDatetime,
    StringConstraints,
    field_validator,
)

from app.modules.calendars.event_models import TZID_MAX
from app.modules.calendars.intervals import Interval

# A request names at most this many ids; the service allows 50 people (422
# `calendar.too_many_people`), this only bounds what is parsed.
PEOPLE_PARSED = 200
SLOTS_MAX = 100
DURATION_MAX = 24 * 60
CURSOR_MAX = 200


class FreeBusyIn(BaseModel):
    """Whose busy times in `[start, end)`: people (user ids; an agent's id answers an
    empty list), at most 50, at most 62 days. `except_event`: the event being changed;
    its rows (a series with its overrides) are left out when the asker sees it in full,
    otherwise the id is ignored without a word; `except_occurrence` narrows a series to
    one occurrence."""

    model_config = ConfigDict(extra="forbid")

    people: list[uuid.UUID] = Field(max_length=PEOPLE_PARSED)
    start: AwareDatetime
    end: AwareDatetime
    except_event: uuid.UUID | None = None
    except_occurrence: NaiveDatetime | None = Field(
        default=None,
        description=(
            "With `except_event` naming a series: only this occurrence (its wall time in "
            "the series' zone, ISO without offset) is left out."
        ),
    )


class BusyOut(BaseModel):
    """A busy time (or a free slot): two instants, nothing else."""

    start: datetime
    end: datetime

    @classmethod
    def of(cls, interval: Interval) -> "BusyOut":
        return cls(start=interval.start, end=interval.end)


class PersonBusyOut(BaseModel):
    person_id: uuid.UUID
    busy: list[BusyOut]


class FreeBusyOut(BaseModel):
    """One entry per person or agent asked for that the asker may find (the directory's
    rule), in the order asked; any other id is left out. `not_computable`: the people
    whose own calendar holds too many occurrences in the window (more than 2,000) to
    answer, in the order asked, ids only; they have no entry in `people`."""

    people: list[PersonBusyOut]
    not_computable: list[uuid.UUID]


class WorkingHoursIn(BaseModel):
    """Wall times of the zone, on ISO weekdays (Monday 1)."""

    model_config = ConfigDict(extra="forbid")

    days: list[Annotated[int, Field(ge=1, le=7)]] = Field(min_length=1, max_length=7)
    start: time
    end: time

    @field_validator("start", "end")
    @classmethod
    def _wall(cls, value: time) -> time:
        if value.tzinfo is not None:
            raise ValueError("working hours are wall times, without an offset")
        return value


class FreeSlotsIn(FreeBusyIn):
    """Slots of `duration_minutes` in `[start, end)` where every person is free, within
    `hours` (standard Monday to Friday, 9 to 17) in `time_zone` (standard the asker's
    own, else UTC). `cursor`: from an earlier answer, the slots after it."""

    duration_minutes: int = Field(
        ge=5,
        le=DURATION_MAX,
        description="A multiple of 5 (else 422 `calendar.invalid_duration`).",
    )
    time_zone: Annotated[str, StringConstraints(max_length=TZID_MAX)] | None = None
    hours: WorkingHoursIn | None = None
    limit: int = Field(default=10, ge=1, le=SLOTS_MAX)
    cursor: Annotated[str, StringConstraints(max_length=CURSOR_MAX)] | None = None


class FreeSlotsOut(BaseModel):
    """A page of free slots; `not_considered`: the people whose calendar is too dense to
    compute (as free/busy's `not_computable`), left out of the search, the same on
    every page."""

    items: list[BusyOut]
    next_cursor: str | None = None
    not_considered: list[uuid.UUID]
