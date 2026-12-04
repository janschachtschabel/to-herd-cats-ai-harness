"""What the subscription routes take and give (plan M10 task 8b): never the address,
only its host."""

import uuid
from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.modules.calendars.models import DEFAULT_TIME_ZONE, CalendarColor
from app.modules.calendars.schemas import CalendarName, TimeZone
from app.modules.calendars.subscription_models import CalendarSubscription
from app.modules.calendars.subscription_urls import MAX_URL_CHARS

Url = Annotated[str, Field(min_length=1, max_length=MAX_URL_CHARS + 64)]


class SubscriptionCreate(BaseModel):
    """A new calendar of the space filled from an `.ics` address (`calendar.moderate`;
    counts toward the space's 20 calendars). `url`: `https://` or `webcal://`, no user
    part (422 `subscription.url_not_https`, `.url_credentials`, `.url_private`,
    `.url_invalid`)."""

    model_config = ConfigDict(extra="forbid")

    url: Url
    name: CalendarName
    color: CalendarColor = CalendarColor.BLUE
    time_zone: TimeZone = DEFAULT_TIME_ZONE


class SubscriptionUpdate(BaseModel):
    """A new address and/or `paused` (false: resume; its failures are forgotten and it
    is fetched at once). Fields left out stay; neither can be null."""

    model_config = ConfigDict(extra="forbid")

    url: Url | None = None
    paused: bool | None = None
    version: int

    @field_validator("url", "paused")
    @classmethod
    def _not_null(cls, value: object) -> object:
        if value is None:  # runs only for fields the client sent
            raise ValueError("cannot be null")
        return value


class SubscriptionOut(BaseModel):
    """`host`: the address's host (the address itself is never shown: it may hold a
    secret). `fetched_at`: the last fetch that worked (null: none yet);
    `next_fetch_at`: when it is due; `failures`: failed fetches in a row (at 5 it is
    paused and the space's moderators are told); `last_code`: why the last fetch
    failed (`subscription.*`, `calendar.import_too_costly`; null after one that worked);
    `paused_at`: since when it is paused (null: running)."""

    id: uuid.UUID
    calendar_id: uuid.UUID
    space_id: uuid.UUID
    host: str
    fetched_at: datetime | None
    next_fetch_at: datetime
    failures: int
    last_code: str | None
    paused_at: datetime | None
    version: int

    @classmethod
    def of(cls, subscription: CalendarSubscription) -> "SubscriptionOut":
        return cls(
            id=subscription.id,
            calendar_id=subscription.calendar_id,
            space_id=subscription.space_id,
            host=subscription.host,
            fetched_at=subscription.fetched_at,
            next_fetch_at=subscription.next_fetch_at,
            failures=subscription.failures,
            last_code=subscription.last_code,
            paused_at=subscription.paused_at,
            version=subscription.version,
        )
