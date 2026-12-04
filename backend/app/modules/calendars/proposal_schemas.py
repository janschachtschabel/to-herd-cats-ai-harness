"""Event proposals as the API shows and decides them (plan M10 task 19)."""

import uuid
from datetime import date, datetime, timedelta
from typing import Literal

from pydantic import BaseModel, ConfigDict

from app.modules.calendars.event_models import EventVisibility
from app.modules.calendars.proposal_models import CalendarEventProposal, EventProposalState

Names = dict[tuple[str, uuid.UUID], str]


class EventProposalAttendeeOut(BaseModel):
    """`name`: the name the person or agent goes by (null: no longer one of the
    organisation), as the accepted event's attendee list would show it."""

    type: Literal["user", "agent"]
    id: uuid.UUID
    name: str | None


class EventProposalOut(BaseModel):
    """An event an agent's run proposes to me: the event as it would be made
    (`starts_at`/`ends_at`, all-day: 00:00 UTC of `first_day` and of the day after
    `last_day`; `time_zone` null for all-day), who would be invited, the agent and its
    run, when it was proposed (`created_at`) and until when it can be accepted
    (`expires_at`)."""

    id: uuid.UUID
    calendar_id: uuid.UUID
    agent_id: uuid.UUID
    run_id: uuid.UUID
    title: str
    description: str
    location: str
    all_day: bool
    starts_at: datetime
    ends_at: datetime
    first_day: date | None
    last_day: date | None
    time_zone: str | None
    rrule: str | None
    visibility: EventVisibility
    busy: bool
    attendees: list[EventProposalAttendeeOut]
    state: EventProposalState
    event_id: uuid.UUID | None
    created_at: datetime
    expires_at: datetime
    version: int

    @classmethod
    def of(cls, proposal: CalendarEventProposal, names: Names | None = None) -> "EventProposalOut":
        """`names`: by (type, id), from `ProposalService.names`."""
        known = names or {}
        days = (
            (proposal.starts_at.date(), (proposal.ends_at - timedelta(days=1)).date())
            if proposal.all_day
            else (None, None)
        )
        return cls(
            id=proposal.id,
            calendar_id=proposal.calendar_id,
            agent_id=proposal.agent_id,
            run_id=proposal.run_id,
            title=proposal.title,
            description=proposal.description,
            location=proposal.location,
            all_day=proposal.all_day,
            starts_at=proposal.starts_at,
            ends_at=proposal.ends_at,
            first_day=days[0],
            last_day=days[1],
            time_zone=proposal.tzid,
            rrule=proposal.rrule,
            visibility=EventVisibility(proposal.visibility),
            busy=proposal.busy,
            attendees=[
                EventProposalAttendeeOut(
                    type=a["type"], id=a["id"], name=known.get((a["type"], uuid.UUID(a["id"])))
                )
                for a in proposal.attendees
            ],
            state=EventProposalState(proposal.state),
            event_id=proposal.event_id,
            created_at=proposal.created_at,
            expires_at=proposal.expires_at,
            version=proposal.version,
        )


class EventProposalDecisionIn(BaseModel):
    """The proposal's `version` read."""

    model_config = ConfigDict(extra="forbid")

    version: int
