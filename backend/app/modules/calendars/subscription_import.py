"""A subscription's file written into its calendar (plan M10 decision 11, task 8b):
through the one import path (`importing.write_parsed`, task 7b: matched by UID, every
row's times checked against the import's work budget, each event in a savepoint,
announced through `event_writes.ON_ANNOUNCE`, so reminders reckon), acting as the
system (`system_actor`): it organises every event it writes, so nobody is busy by them
or reminded of them unless she sets a reminder, and the calendar is read-only for
everyone else (`calendar.read_only`).

- The calendar mirrors the file: a live series whose UID the file no longer holds is
  deleted outright, with no tombstone (module review M10a, B-1: a source that renames
  its events at every request would otherwise pile up a generation per fetch); its
  overrides, attendees, reminders and notifications go by the foreign keys, the
  deletion is announced with ids only, and whoever held a notification of it is told
  her activity changed. An override the file no longer holds, and a series the import
  leaves with no live occurrence, become tombstones there and are then deleted the
  same way (`_sweep`, re-check RC-M10a-1: a source naming other exceptions at every
  request would pile them up just so). An event the file holds but that was left out,
  by the reader for any reason (`Parsed.left_out`: skipped, over the limit or the
  budget) or when writing (refused, over the budget), keeps its stored row. When an
  event may have been left out whose UID is not known (`Parsed.uid_unknown`: no UID,
  a broken line, no calendar), nothing is deleted at all (review M10 task 8b, R8b-2).
- A file that holds no calendar at all (an HTML page, say) is refused
  (`subscription.not_calendar`) and changes nothing: a server's error page never
  empties a calendar. A calendar without events empties it only when the answer
  before was empty too (`answered_empty`): the first empty answer writes nothing
  (`Mirrored.held_empty`), so a server's empty error answer never wipes the people's
  reminders at once (review M10 task 8b, R8b-7).
- `Mirrored.partial`: an event of the file was left out (by the reader or the
  write) or may have been; the fetch then keeps no ETag, so the next one reads the
  file whole again.
- No `calendar.imported` audit per fetch (a subscription fetches every hour); the
  people's changes to a subscription are audited (`subscriptions.py`).
"""

import uuid
from collections.abc import Sequence
from dataclasses import dataclass

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.actor import Actor
from app.core.principal import Principal, SystemRole
from app.modules.calendars import importing
from app.modules.calendars.event_models import CalendarEvent
from app.modules.calendars.event_repository import EventRepository
from app.modules.calendars.event_writes import DELETED, emit_change
from app.modules.calendars.ical import problems
from app.modules.calendars.ical.reading import Parsed
from app.modules.calendars.reminder_schedule import tell
from app.modules.calendars.subscription_fetch import FetchFailed
from app.modules.calendars.subscription_models import CalendarSubscription
from app.modules.calendars.subscription_repository import SubscriptionRepository


@dataclass(frozen=True, slots=True)
class Mirrored:
    result: importing.ImportResult
    removed: int
    partial: bool = False
    held_empty: bool = False


def system_actor(org_id: uuid.UUID) -> Actor:
    """The installation as the actor of a fetch: no rights of its own, no groups."""
    return Actor(org_id, Principal.system(), SystemRole.MEMBER, frozenset())


async def mirror(
    session: AsyncSession, subscription: CalendarSubscription, parsed: Parsed
) -> Mirrored:
    """Writes the file into the subscription's calendar (the caller's transaction)."""
    if not parsed.events and problems.UNREADABLE in parsed.problems:
        raise FetchFailed("subscription.not_calendar")
    empty = not parsed.events and not parsed.left_out and not parsed.uid_unknown
    if empty and not subscription.answered_empty:
        subscription.answered_empty = True
        return Mirrored(importing.ImportResult(), 0, held_empty=True)
    subscription.answered_empty = empty
    repo = SubscriptionRepository(session, subscription.org_id)
    calendar = await repo.calendar(subscription)
    actor = system_actor(subscription.org_id)
    result = await importing.write_parsed(session, actor, calendar, parsed)
    removed = 0
    if not parsed.uid_unknown:
        keep = sorted({draft.uid for draft in parsed.events} | parsed.left_out)
        removed = await _remove(session, actor, repo, await repo.stale_series(calendar.id, keep))
    await _sweep(session, repo, calendar.id)
    partial = bool(parsed.left_out) or parsed.uid_unknown or result.left_out > 0
    return Mirrored(result, removed, partial=partial)


async def _remove(
    session: AsyncSession,
    actor: Actor,
    repo: SubscriptionRepository,
    stale: Sequence[CalendarEvent],
) -> int:
    """Deletes the stale series outright (B-1), announced first with the live
    overrides that go along; the number deleted."""
    if not stale:
        return 0
    ids = [series.id for series in stale]
    events = EventRepository(session, repo.org_id)
    for series in stale:
        overrides = await events.overrides_of(series.id)
        await emit_change(session, actor, series, DELETED, overrides=overrides)
    await _delete(session, repo, ids)
    return len(stale)


async def _sweep(
    session: AsyncSession, repo: SubscriptionRepository, calendar_id: uuid.UUID
) -> None:
    """Deletes the calendar's tombstones outright (re-check RC-M10a-1): an override the
    file dropped, or a series left with no live occurrence, is written as one by the
    import (and announced so); a mirror keeps none (also those made before)."""
    await _delete(session, repo, await repo.tombstones(calendar_id))


async def _delete(
    session: AsyncSession, repo: SubscriptionRepository, ids: Sequence[uuid.UUID]
) -> None:
    if not ids:
        return
    noted = await repo.noted_people(ids)
    await repo.delete_events(ids)
    for user_id in noted:
        await tell(session, repo.org_id, user_id)
