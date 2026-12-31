"""What the tools of `automation_tools.py` take."""

import uuid
from datetime import time
from typing import Annotated, Literal, Self

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, StringConstraints, model_validator

from app.modules.automations.models import (
    DEFAULT_QUIET_SECONDS,
    MAX_INSTRUCTION_CHARS,
    EventType,
)
from app.modules.automations.schemas import EventIn, HeartbeatIn, OnceIn, RecurringIn
from app.modules.tickets.models import TicketKind


class ListAutomationsArgs(BaseModel):
    model_config = ConfigDict(extra="forbid")


class CreateAutomationArgs(BaseModel):
    """Flat, as models fill it in; `schedule` builds what the API takes."""

    model_config = ConfigDict(extra="forbid")

    instruction: Annotated[
        str,
        StringConstraints(strip_whitespace=True, min_length=1, max_length=MAX_INSTRUCTION_CHARS),
    ]
    kind: Literal["once", "recurring", "heartbeat", "event"]
    at: AwareDatetime | None = Field(None, description="once: ISO time with its offset")
    cron: str | None = Field(None, max_length=100, description="recurring: five fields")
    interval_minutes: int | None = Field(None, description="heartbeat: 15 to 1440")
    active_days: list[int] | None = Field(
        None, max_length=7, description="heartbeat: 1 (Monday) to 7; all days if left out"
    )
    active_from: time | None = Field(None, description="heartbeat: local; whole day if left out")
    active_until: time | None = None
    time_zone: str | None = Field(None, max_length=64, description="IANA name; hers if left out")
    event_type: EventType | None = Field(None, description="event: what to listen to")
    space_id: uuid.UUID | None = Field(
        None, description="event: the space to listen to (left out with report_to_channel_id)"
    )
    channel_id: uuid.UUID | None = Field(
        None, description="message.posted: one channel only (all of the space if left out)"
    )
    ticket_kind: TicketKind | None = Field(None, description="ticket.created: one kind only")
    quiet_seconds: int = Field(
        DEFAULT_QUIET_SECONDS, ge=60, le=86_400, description="event: collect this long first"
    )
    report_to_channel_id: uuid.UUID | None = Field(
        None, description="answers go to this channel (into these direct messages if left out)"
    )

    @model_validator(mode="after")
    def _complete(self) -> Self:
        needed = {
            "once": self.at,
            "recurring": self.cron,
            "heartbeat": self.interval_minutes,
            "event": self.event_type,
        }[self.kind]
        if needed is None:
            raise ValueError(f"{self.kind} needs its time or event")
        if self.kind == "event" and self.space_id is None and self.report_to_channel_id is None:
            raise ValueError("event needs space_id")
        return self

    def schedule(self, zone: str) -> OnceIn | RecurringIn | HeartbeatIn | EventIn:
        zone = self.time_zone or zone
        if self.kind == "once":
            assert self.at is not None
            return OnceIn(kind="once", at=self.at)
        if self.kind == "recurring":
            assert self.cron is not None
            return RecurringIn(kind="recurring", cron=self.cron, time_zone=zone)
        if self.kind == "heartbeat":
            assert self.interval_minutes is not None
            return HeartbeatIn(
                kind="heartbeat",
                interval_minutes=self.interval_minutes,
                active_days=self.active_days or list(range(1, 8)),
                active_from=self.active_from or time(0),
                active_until=self.active_until or time(0),
                time_zone=zone,
            )
        assert self.event_type is not None
        in_channel = self.report_to_channel_id is not None
        return EventIn(
            kind="event",
            event_type=self.event_type,
            quiet_seconds=self.quiet_seconds,
            filter_ticket_kind=self.ticket_kind,
            watch_space_id=None if in_channel else self.space_id,
            channel_id=None if in_channel else self.channel_id,
        )
