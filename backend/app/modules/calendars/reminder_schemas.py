"""One's reminders of an event as the API takes and shows them (plan M10 task 6)."""

from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field

from app.modules.calendars.reminder_models import MAX_MINUTES, MAX_PER_PERSON

Minutes = Annotated[int, Field(ge=0, le=MAX_MINUTES)]


class RemindersIn(BaseModel):
    """`minutes`: how long before each occurrence (0 to 40,320, each once, at most
    three; empty: none); `version`: the event's version read (it stays as it is)."""

    model_config = ConfigDict(extra="forbid")

    minutes: list[Minutes] = Field(max_length=MAX_PER_PERSON)
    version: int


class RemindersOut(BaseModel):
    """One's reminders of the event row, by minutes before each occurrence."""

    minutes: list[int]
