"""What every write of an event shares (plan M10 task 3b, decision 3, C2).

- `require_writable`: writing needs **full sight** of the event (with "busy" sight
  every attempt is 403 `event.private`, before anything else is said about it) and
  `calendar.write` in its space (403 `auth.permission_denied`); `visibility` changes
  only its organiser or an admin acting for herself on the named way (every by-id write
  is that way; 403 `event.visibility_organiser_only`). Every later write path
  (attendees, import, agent tools) calls this one function.
  A calendar of a kind other than `local` (a subscription, task 8b) is read-only: 409
  `calendar.read_only`, said only to someone who may write there; a linked calendar
  (`external`) is written here only through a `two_way` link (task 13b,
  `writable_kind`). An event mirrored from a provider whose organiser is not the
  account's person (I12) takes only a change of `busy` here (her answer and reminders
  never come through here): anything else is 409 `event.organised_elsewhere`; so does
  one whose last read left something out (task 14 review R14-3, 409
  `calendar_sync.lossy_read`).
- `require_version`: the version the client read, else 409 `event.version_conflict`
  with `current_version` (said only to someone who passed `require_writable`).
- `refusals_roll_back`: a write runs in a savepoint; a refusal (any `AppError`) rolls
  it back and raises. Nothing here commits: the caller owns the transaction (an HTTP
  request, an import, an agent's step; review M10 task 3b, R3b-5). What the audit
  recorded before a refusal (an admin's look into a foreign space,
  `space.admin_access`; a private event read by admin power) outlives the caller's
  rollback through `audit.kept` (review M10 task 1, R1-M2).
- A write by admin power alone (a private event of someone else, or `calendar.write`
  only through the admin role) is audited, one `calendar.admin_write` per write with
  ids, the scope and the changed fields' names.
- Outbox: `calendar_event.updated` (the changed fields' names), `calendar_event.deleted`
  and `calendar_event.created`, with ids only; a deleted event stays a tombstone
  (`deleted_at`) for 30 days (`core/retention.py`). Every write announces itself
  (`announce`), and the hooks `ON_ANNOUNCE` run then with the rows it wrote (Task 6:
  their reminders reckoned anew, `reminder_effects.reckon`).
- `raise_sequence`: iCalendar's SEQUENCE of a row rises with each change of when it
  happens (task 7b); every write path that changes a row's times calls it.
"""

import uuid
from collections.abc import AsyncIterator, Awaitable, Callable, Iterable, Mapping, Sequence
from contextlib import asynccontextmanager
from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession
from uuid_utils.compat import uuid7

from app.core.access import Action, held_by_admin_power, require
from app.core.actor import Actor
from app.core.errors import Conflict, Forbidden, NotFound
from app.core.models_base import utcnow
from app.core.outbox import emit
from app.modules.audit.recorder import record_event_admin_write
from app.modules.calendars import sight
from app.modules.calendars.event_models import CalendarEvent
from app.modules.calendars.models import CalendarKind
from app.modules.calendars.repository import CalendarRepository
from app.modules.calendars.sight import Seen, Sight
from app.modules.calendars.sync.models import LinkMode
from app.modules.calendars.sync.repository import SyncRepository

UID_DOMAIN = "to-herd-cats-ai"
CREATED = "calendar_event.created"
UPDATED = "calendar_event.updated"
DELETED = "calendar_event.deleted"

CONTENT_FIELDS = ("title", "description", "location", "status", "visibility", "busy")
SERIES_FIELDS = ("rrule", "rdates", "exdates")
# The stored fields that place a row's occurrences in time (or call them off).
PLACING_FIELDS = frozenset({"all_day", "starts_at", "ends_at", "tzid", "status", *SERIES_FIELDS})


@dataclass(frozen=True, slots=True)
class Announced:
    """What a write announced: its kind and, for an update, the stored fields' names."""

    kind: str
    fields: frozenset[str]

    @property
    def places(self) -> bool:
        """Whether the write may have placed occurrences anew: it made or deleted rows,
        or changed a field of `PLACING_FIELDS` (a title or the attendees do not)."""
        return self.kind != UPDATED or not self.fields.isdisjoint(PLACING_FIELDS)


# What runs once a write announced itself: (session, event, overrides it wrote too, what).
type OnAnnounce = Callable[
    [AsyncSession, CalendarEvent, Sequence[CalendarEvent], Announced], Awaitable[None]
]
ON_ANNOUNCE: list[OnAnnounce] = []
# The stored fields a change can touch, by which `calendar_event.updated` names it.
STORED_FIELDS = (
    *CONTENT_FIELDS,
    "all_day",
    "starts_at",
    "ends_at",
    "tzid",
    *SERIES_FIELDS,
)


class Scope(StrEnum):
    """Which occurrences of a series a write touches (decision 6): `this` one (an
    override, or an EXDATE when deleting), this and the `following` (a split), or
    `all` (the series row; the only scope of an event that is no series)."""

    THIS = "this"
    FOLLOWING = "following"
    ALL = "all"


@dataclass(frozen=True, slots=True)
class Change:
    """What a client changes, by API name (`CONTENT_FIELDS` and
    `event_times.TIME_FIELDS`): only the fields it sent."""

    values: Mapping[str, Any] = field(default_factory=dict)

    def content(self) -> dict[str, Any]:
        return {name: self.values[name] for name in CONTENT_FIELDS if name in self.values}

    def names_series(self) -> bool:
        return any(name in self.values for name in SERIES_FIELDS)


def new_uid() -> str:
    """A UID for an event made here (a new event, the part a split makes)."""
    return f"{uuid7()}@{UID_DOMAIN}"


def private() -> Forbidden:
    return Forbidden(code="event.private")


def read_only() -> Conflict:
    """A calendar whose events nobody writes here (every kind but `local`)."""
    return Conflict("The calendar is filled from elsewhere", code="calendar.read_only")


def held_elsewhere(code: str) -> Conflict:
    """An event mirrored from a provider that takes only `busy` here (`code`: why)."""
    return Conflict("The event is held by its provider", code=code)


# What may change of an event organised elsewhere (I12) or read lossily (R14-3).
ELSEWHERE_FIELDS = frozenset({"busy"})


async def writable_kind(session: AsyncSession, org_id: uuid.UUID, calendar_id: uuid.UUID) -> bool:
    """Whether events are written here in the calendar: `local`, or `external` through
    a `two_way` link."""
    kind = await CalendarRepository(session, org_id).kind_of(calendar_id)
    if kind in (CalendarKind.LOCAL, None):
        return True
    if kind is CalendarKind.EXTERNAL:
        mode = await SyncRepository(session, org_id).mode_of(calendar_id)
        return mode == LinkMode.TWO_WAY
    return False


async def require_writable(
    session: AsyncSession,
    actor: Actor,
    seen: Seen,
    *,
    changes_visibility: bool = False,
    changes: frozenset[str] | None = None,
) -> None:
    """Raises unless the actor may write the event it sees as `seen`; `changes`: the
    names of the fields a change sends (None: anything, a deletion or the attendees)."""
    event = seen.event
    if seen.sight is not Sight.FULL:
        raise private()
    try:
        await require(session, actor, Action.CALENDAR_WRITE, event.space_id)
    except (NotFound, Forbidden):
        raise Forbidden(code="auth.permission_denied") from None
    if not await writable_kind(session, actor.org_id, event.calendar_id):
        raise read_only()
    held = await SyncRepository(session, actor.org_id).held_here(event.series_id or event.id)
    if held is not None and (changes is None or not changes <= ELSEWHERE_FIELDS):
        raise held_elsewhere(held)
    if changes_visibility and not (sight.organises(actor, event) or sight.admin_power(actor)):
        raise Forbidden(code="event.visibility_organiser_only")


def require_version(event: CalendarEvent, version: int) -> None:
    if event.version != version:
        raise Conflict(
            "The event changed meanwhile",
            code="event.version_conflict",
            details={"current_version": event.version},
        )


@asynccontextmanager
async def refusals_roll_back(session: AsyncSession) -> AsyncIterator[None]:
    """The write inside runs in a savepoint; a refusal rolls only it back and raises.
    It never commits (the caller's transaction is the caller's)."""
    async with session.begin_nested():
        yield


# The stored field each API name of a change writes (review M10 task 3b, R3b-11: one
# naming, the columns', in the audit and the outbox).
_STORED_NAME = {"first_day": "starts_at", "last_day": "ends_at", "time_zone": "tzid"}


def stored_names(values: Iterable[str]) -> list[str]:
    return sorted({_STORED_NAME.get(name, name) for name in values})


def snapshot(event: CalendarEvent) -> dict[str, Any]:
    return {name: getattr(event, name) for name in STORED_FIELDS}


def changed_fields(before: Mapping[str, Any], event: CalendarEvent) -> list[str]:
    return sorted(name for name, old in before.items() if getattr(event, name) != old)


# iCalendar's SEQUENCE is a signed 32-bit integer (RFC 5545 3.8.7.4).
MAX_SEQUENCE = 2**31 - 1


def raise_sequence(row: CalendarEvent, fields: Iterable[str]) -> None:
    """The row's `sequence` rises when a write changed when it happens (a field of
    `PLACING_FIELDS`: start, end, zone, rule, dates or status; RFC 5545 3.8.7.4), on
    every write path; a change of its content alone leaves it."""
    if not PLACING_FIELDS.isdisjoint(fields) and row.sequence < MAX_SEQUENCE:
        row.sequence += 1


def tombstone(event: CalendarEvent) -> None:
    event.deleted_at = utcnow()
    event.version += 1


async def announce(
    session: AsyncSession,
    actor: Actor,
    event: CalendarEvent,
    kind: str,
    fields: Iterable[str] | None = None,
    *,
    overrides: Iterable[CalendarEvent] = (),
) -> None:
    """The outbox event of a change: ids, for an update the fields' names, and for a
    series the ids of the overrides the change wrote too (moved, re-homed, changed or
    made tombstones; review M10 task 3b, R3b-12)."""
    written, names = list(overrides), frozenset(fields or ())
    await emit_change(session, actor, event, kind, names, overrides=written)
    for hook in ON_ANNOUNCE:
        await hook(session, event, written, Announced(kind, names))


async def emit_change(
    session: AsyncSession,
    actor: Actor,
    event: CalendarEvent,
    kind: str,
    fields: Iterable[str] | None = None,
    *,
    overrides: Iterable[CalendarEvent] = (),
) -> None:
    """`announce`'s outbox event alone, without the hooks: for a row deleted outright
    (a subscription's event that left its file), where nothing is left to reckon."""
    payload: dict[str, Any] = {"calendar_id": str(event.calendar_id)}
    names = frozenset(fields or ())
    if kind == UPDATED:
        payload["fields"] = sorted(names)
    touched = sorted({str(override.id) for override in overrides})
    if touched:
        payload["overrides"] = touched
    await emit(
        session,
        type=kind,
        actor=actor,
        space_id=event.space_id,
        subject_type="calendar_event",
        subject_id=event.id,
        payload=payload,
    )


async def audit_admin_write(
    session: AsyncSession,
    actor: Actor,
    seen: Seen,
    *,
    change: str,
    scope: Scope,
    fields: Iterable[str],
    overrides_by_power: bool = False,
) -> None:
    """One `calendar.admin_write` if the write needed admin power: full sight of a
    private event of someone else (the event, or an override the write reached:
    `overrides_by_power`), or `calendar.write` only through the admin role."""
    event = seen.event
    by_power = (
        overrides_by_power
        or sight.by_admin_power(actor, event, reads=True, attends=seen.attends, named=True)
        or await held_by_admin_power(session, actor, Action.CALENDAR_WRITE, event.space_id)
    )
    if by_power:
        await record_event_admin_write(
            session,
            actor,
            (event.id, event.space_id, event.calendar_id),
            change=change,
            scope=scope.value,
            fields=fields,
        )
