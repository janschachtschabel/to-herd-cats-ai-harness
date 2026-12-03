"""What a feed holds, written as an iCalendar file (plan M10 decision 11, decision 3).

- A feed follows its person's rights at every fetch by the lists' rule (C1, never
  admin power: `named=False`): a calendar's feed holds the calendar's events she reads
  as a member or attends (`sight.listed_events_sql`), "Meine Termine" those she
  organises or is invited to (`sight.attends_sql`), only in calendars that are not
  archived. In "Meine Termine" an override she does not attend (taken off one
  occurrence) is not hers: an EXDATE of its series, as the window with `mine=true`
  leaves it out (review R8a-1). Each row is judged by `sight.of`; a private event of someone else is
  "busy" only, a busy-only feed shows every row so. A redacted row is written under
  its opaque UID for this feed (`Purpose.FEED`, the feed's id as audience: never
  joinable with an export or another feed); without `HERD_SECRET_KEY` it is left out,
  and a busy-only feed answers 503 (`prepare`).
- Order: series and single events with their overrides (an override she does not
  see is an EXDATE), then overrides she sees without their series (detached
  instances, as an event's own export writes them), then tombstones as cancelled
  (`STATUS:CANCELLED`, times only). A UID written once is not written again (one
  file holds each UID once: "Meine Termine" spans calendars, and a deleted event's
  UID may live again).
- Streamed like a calendar's export (`exporting.calendar_chunks`): a page at a time
  on a reading session of its own whose transaction ends (rolled back) once the page
  is loaded and before its first chunk is sent.
"""

import uuid
from collections.abc import AsyncIterator, Sequence
from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import and_
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.access import member_space_ids
from app.core.actor import Actor
from app.core.config import Settings
from app.modules.calendars import sight
from app.modules.calendars.event_models import CalendarEvent
from app.modules.calendars.export_rows import Reader, Row, as_cancelled, as_instance
from app.modules.calendars.exporting import SecretKeyMissing, build_each, build_rows, reader_of
from app.modules.calendars.feed_auth import Resolved
from app.modules.calendars.feed_event_repository import FeedEventRepository, FeedRule, Seen
from app.modules.calendars.feed_models import CalendarFeed
from app.modules.calendars.ical import writing
from app.modules.calendars.ical.drafts import ExportEvent
from app.modules.calendars.ical.opaque import Purpose
from app.modules.calendars.metrics import FEED_REQUESTS
from app.modules.calendars.repository import CalendarRepository
from app.modules.calendars.sight import Sight
from app.modules.calendars.transfer_repository import TransferRepository


@dataclass(frozen=True, slots=True)
class Prepared:
    resolved: Resolved
    name: str | None
    reader: Reader


async def prepare(session: AsyncSession, resolved: Resolved, settings: Settings) -> Prepared:
    """The file's name (a calendar's, while its person lists it) and its reader. A
    busy-only feed without `HERD_SECRET_KEY` (gone since it was made) is 503
    `calendar.secret_key_missing`: a server error, so a client keeps its last copy,
    never an empty file that drops every block (review R8a-6)."""
    actor, feed = resolved.actor, resolved.feed
    exporter = reader_of(actor, settings)
    if feed.busy_only and exporter.key is None:
        FEED_REQUESTS.labels(outcome="unavailable").inc()
        raise SecretKeyMissing()
    reader = Reader(str(feed.id), exporter.key, Purpose.FEED)
    name = None
    if feed.calendar_id is not None:
        calendar = await CalendarRepository(session, actor.org_id).find(
            feed.calendar_id, member_space_ids(actor)
        )
        if calendar is not None:
            space = TransferRepository(session, actor.org_id)
            name = calendar.name or await space.space_name(calendar.space_id)
    FEED_REQUESTS.labels(outcome="served").inc()
    return Prepared(resolved, name, reader)


def rule_of(resolved: Resolved) -> FeedRule:
    actor, feed = resolved.actor, resolved.feed
    attends = sight.attends_sql(actor)
    if feed.calendar_id is None:
        where = attends
    else:
        where = and_(CalendarEvent.calendar_id == feed.calendar_id, sight.listed_events_sql(actor))
    return FeedRule(where, attends, sight.reads_sql(actor))


async def chunks(session: AsyncSession, prepared: Prepared, now: datetime) -> AsyncIterator[bytes]:
    """The feed as an `.ics` file, chunk by chunk (`session`: the reading one)."""
    actor = prepared.resolved.actor
    writer = writing.Writer(name=prepared.name, now=now)
    yield writer.head()
    repo = FeedEventRepository(session, actor.org_id)
    rule = rule_of(prepared.resolved)
    written: set[tuple[str, datetime | None]] = set()
    after: uuid.UUID | None = None
    while page := await repo.series_page(rule, after, deleted=False):
        after = page[-1][0].id
        overrides = await repo.overrides_of([e.id for e, _, _ in page], rule)
        judged, parts = _judged(prepared, page), _judged(prepared, overrides)
        events = await build_rows(session, actor, judged, parts, prepared.reader, now)
        await session.rollback()  # no transaction, no connection, while the reader reads
        for event in _new(events, written):
            yield writer.event(event)
    after = None
    while lone := await repo.lone_page(rule, after):
        after = lone[-1][0].id
        events = await _instances(session, prepared, lone, now)
        await session.rollback()
        for event in _new(events, written):
            yield writer.event(event)
    after = None
    while gone := await repo.series_page(rule, after, deleted=True):
        after = gone[-1][0].id
        cancelled = [
            as_cancelled(Row(e, s), prepared.reader, now) for e, s in _judged(prepared, gone)
        ]
        await session.rollback()
        for event in _new([c for c in cancelled if c is not None], written):
            yield writer.event(event)
    await session.rollback()  # the query that found no further page opened one
    yield writer.end()


def _judged(prepared: Prepared, rows: Sequence[Seen]) -> list[tuple[CalendarEvent, Sight]]:
    """Each row as the feed's person sees it by the lists' rule; all "busy" at most in
    a busy-only feed."""
    actor, feed = prepared.resolved.actor, prepared.resolved.feed
    return [(event, _sight(actor, feed, event, attends, reads)) for event, attends, reads in rows]


def _sight(
    actor: Actor, feed: CalendarFeed, event: CalendarEvent, attends: bool, reads: bool
) -> Sight:
    if feed.calendar_id is None and not attends:
        return Sight.NONE  # "Meine Termine": an override she was taken off is an EXDATE
    shown = sight.of(actor, event, reads=reads, attends=attends, named=False)
    return Sight.BUSY if feed.busy_only and shown is Sight.FULL else shown


async def _instances(
    session: AsyncSession, prepared: Prepared, lone: Sequence[Seen], now: datetime
) -> list[ExportEvent]:
    """Overrides seen without their series, each as a detached instance of it."""
    actor = prepared.resolved.actor
    series = await FeedEventRepository(session, actor.org_id).series_rows(
        [e.series_id for e, _, _ in lone if e.series_id is not None]
    )
    built = await build_each(session, actor, _judged(prepared, lone), [], prepared.reader, now)
    made = []
    for (event, _, _), alone in zip(lone, built, strict=True):
        master = series.get(event.series_id) if event.series_id else None
        if alone is None or master is None or event.recurrence_id is None:
            continue
        instance = as_instance(alone, master, event.recurrence_id)
        if instance is not None:
            made.append(instance)
    return made


def _new(
    events: Sequence[ExportEvent], written: set[tuple[str, datetime | None]]
) -> list[ExportEvent]:
    fresh = []
    for event in events:
        uid = (event.opaque_uid or "") if event.redacted else event.uid
        key = (uid, event.recurrence_id)
        if key not in written:
            written.add(key)
            fresh.append(event)
    return fresh
