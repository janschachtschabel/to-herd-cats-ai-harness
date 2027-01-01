"""What an activity entry of a calendar, mail or Drive reason is about (`ActivityOut` in
`activity_schemas.py` names them)."""

import uuid
from datetime import datetime

from pydantic import BaseModel


class ActivityCalendarEvent(BaseModel):
    """The calendar event an `invitation`, `invite_reply` or `event_reminder` is about
    (plan M10 tasks 4 and 6; its address: `/api/events/{id}`); shown only while the
    person attends it (in full) or, for a reminder, belongs to its space.
    `cancelled`: called off or deleted; `response`: the person's own answer (null when
    she organises it or is not invited); `occurs_at`: the start of the occurrence a
    reminder is about (all-day: its day at 00:00 UTC, the same day everywhere, like
    `starts_at`; null otherwise); `redacted`: a private event she does not
    attend, shown by its times only (`title` null)."""

    id: uuid.UUID
    title: str | None
    starts_at: datetime
    ends_at: datetime
    all_day: bool
    cancelled: bool
    response: str | None
    occurs_at: datetime | None
    redacted: bool


class ActivityCalendarSubscription(BaseModel):
    """The calendar subscription a `calendar_paused` notification is about (plan M10
    task 8b: it failed five times in a row and was paused; its address:
    `/api/calendar-subscriptions/{id}`); shown while the person moderates its space.
    `host`: the address's host; `paused`: whether it is still paused now."""

    id: uuid.UUID
    calendar_id: uuid.UUID
    space_id: uuid.UUID
    host: str
    paused: bool


class ActivityCalendarAccount(BaseModel):
    """The linked calendar's account a `calendar_sync` notification is about (plan M10
    task 13c; its address: `/api/calendar/accounts/{id}`); shown to its person while it
    exists. What holds now: `state` (`active`, `failing`, `needs_reconnect`,
    `paused`), `last_code` (the last failure's code, never text of an answer),
    `conflicts` (kept conflicts, `/api/calendar/conflicts`), `too_large` (links no
    longer read) and `gone` (links whose remote calendar the provider no longer has,
    task 14 review R14-10)."""

    id: uuid.UUID
    provider: str
    state: str
    last_code: str | None
    conflicts: int
    too_large: int
    gone: int


class ActivityEventProposal(BaseModel):
    """The event proposal an `event_proposal` notification is about (plan M10 task 19:
    an agent's run proposed an event to her; its address:
    `/api/calendar/proposals/{id}`); shown to its person while it is open and has not
    expired. Its agent is the entry's `author`."""

    id: uuid.UUID
    title: str
    starts_at: datetime
    ends_at: datetime
    all_day: bool


class ActivityMailbox(BaseModel):
    """The mailbox a `mail_paused` notification is about (plan M11 task 15a; its
    address: `/api/mailboxes/{id}`); shown to its owner, or while the person moderates
    its space (`space_id`; null: her own). `state` as it is now, `last_code` why (a
    `mail.*` code); never the address: `label` is null where it was the address (a
    mailbox connected without a label, review R15a-2)."""

    id: uuid.UUID
    label: str | None
    space_id: uuid.UUID | None
    state: str
    last_code: str | None


class ActivityPage(BaseModel):
    """The watched page a `page_watch` notification is about; the entry's author is who
    wrote it last."""

    id: uuid.UUID
    title: str
    space_id: uuid.UUID
    space_name: str


class ActivityDriveAccount(BaseModel):
    """The Drive connection a `drive_reconnect` notification is about (plan M11 task 3;
    its address: `/api/drive/accounts/{id}`); shown to its owner, or while the person
    moderates its space (`space_id`; null: her own). `state` as it is now."""

    id: uuid.UUID
    label: str
    space_id: uuid.UUID | None
    state: str
