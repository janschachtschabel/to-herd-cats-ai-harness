"""The arguments of the calendar's proposing and writing tools (plan M10 decision 20,
task 19; `calendar_writing.py`): an event named as when a client makes or changes one
(`calendars/event_schemas.py`), people and agents of the system as attendees; an
address is refused there (`invite_external` adds addresses, level 4)."""

import uuid
from datetime import date
from typing import Annotated, Self

from pydantic import (
    AwareDatetime,
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    StringConstraints,
    model_validator,
)

from app.modules.calendars.attendee_lists import Invitee, Kind
from app.modules.calendars.attendee_models import EMAIL_MAX, NAME_MAX
from app.modules.calendars.event_models import (
    DESCRIPTION_MAX,
    LOCATION_MAX,
    RRULE_MAX,
    TITLE_MAX,
    TZID_MAX,
    EventVisibility,
)
from app.modules.calendars.event_schemas import EventUpdate
from app.modules.calendars.event_times import Times
from app.modules.calendars.event_writes import Change, Scope
from app.modules.calendars.invitation_schemas import AttendeeIn
from app.modules.calendars.proposal_models import MAX_PROPOSAL_ATTENDEES

Title = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=TITLE_MAX)]
Text = Annotated[str, StringConstraints(max_length=DESCRIPTION_MAX)]
Place = Annotated[str, StringConstraints(strip_whitespace=True, max_length=LOCATION_MAX)]
Zone = Annotated[str, StringConstraints(max_length=TZID_MAX)]
Rule = Annotated[str, StringConstraints(max_length=RRULE_MAX)]
MAX_ADDRESSES = 20


class EventFields(BaseModel):
    """An event: with a time of day `starts_at`, `ends_at` (ISO 8601 with offset) and
    `time_zone` (IANA; default: the calendar's); all-day `all_day`, `first_day`,
    `last_day`. `rrule` (RFC 5545, DAILY or slower) makes it a series."""

    model_config = ConfigDict(extra="forbid")

    calendar_id: uuid.UUID
    title: Title
    description: Text = ""
    location: Place = ""
    all_day: bool = False
    starts_at: AwareDatetime | None = None
    ends_at: AwareDatetime | None = None
    first_day: date | None = None
    last_day: date | None = None
    time_zone: Zone | None = None
    rrule: Rule | None = None
    visibility: EventVisibility = EventVisibility.DEFAULT
    busy: bool | None = None
    attendees: list[AttendeeIn] = Field(default_factory=list, max_length=MAX_PROPOSAL_ATTENDEES)

    def times(self) -> Times:
        return Times(
            all_day=self.all_day,
            starts_at=self.starts_at,
            ends_at=self.ends_at,
            first_day=self.first_day,
            last_day=self.last_day,
            tzid=self.time_zone,
            rrule=self.rrule,
        )

    def invitees(self) -> list[Invitee]:
        return [attendee.invitee() for attendee in self.attendees]


class ProposeEventArgs(EventFields):
    pass


class CreateEventArgs(EventFields):
    pass


class UpdateEventArgs(EventUpdate):
    """`event_id` at the `version` read (`read_event`), and only the fields that change;
    `scope` (`all`, `this`, `following`) and `occurrence` (its recurrence id, as
    `list_events` names it) as for a person's change. `attendees`, when given, is the
    whole list of people and agents (addresses stay as they are) of the row written:
    with `scope=this` the occurrence's new override, with `following` the part split
    off (an occurrence with an override already is named by the override's own id)."""

    event_id: uuid.UUID
    scope: Scope = Scope.ALL
    occurrence: Annotated[str, StringConstraints(max_length=32)] | None = None
    attendees: list[AttendeeIn] | None = Field(default=None, max_length=MAX_PROPOSAL_ATTENDEES)

    def change(self) -> Change:
        own = {"version", "event_id", "scope", "occurrence", "attendees"}
        return Change({name: getattr(self, name) for name in self.model_fields_set - own})

    def invitees(self) -> list[Invitee]:
        return [attendee.invitee() for attendee in self.attendees or []]


class Address(BaseModel):
    model_config = ConfigDict(extra="forbid")

    email: Annotated[EmailStr, StringConstraints(max_length=EMAIL_MAX)]
    name: Annotated[str, StringConstraints(strip_whitespace=True, max_length=NAME_MAX)] = ""


class InviteExternalArgs(BaseModel):
    """`event_id` at the `version` read and the addresses to add (the provider tells
    them)."""

    model_config = ConfigDict(extra="forbid")

    event_id: uuid.UUID
    version: int
    addresses: list[Address] = Field(min_length=1, max_length=MAX_ADDRESSES)

    @model_validator(mode="after")
    def _once(self) -> Self:
        folded = [a.email.casefold() for a in self.addresses]
        if len(set(folded)) != len(folded):
            raise ValueError("an address is named twice")
        return self

    def invitees(self) -> list[Invitee]:
        return [Invitee(Kind.EMAIL, None, a.email, a.name) for a in self.addresses]
