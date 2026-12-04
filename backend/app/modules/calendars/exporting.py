"""Exporting events as iCalendar files (plan M10 task 7b, decisions 3 and 10).

- One event (`export_event`): the named way, as reading it by id (`EventService.get`:
  404 `event.not_found` for one the caller may not see, admin power audited). A series
  goes with its overrides; an override always alone, as a detached instance of its
  series (its UID and RECURRENCE-ID in the series' form, R7b-1), which an import
  reads back as that one occurrence, never as the series.
- A calendar (`prepare_calendar`, then `calendar_chunks`): whoever reads it
  (`calendar.read`, the named way: an admin outside the space passes `require`,
  audited). Every row goes through `sight.of` (`export_rows`); a private event of
  someone else shown in full by admin power alone is audited once per admin, event and
  day (`calendar.private_read`) before a byte is sent. The file is streamed: a page of
  series at a time (`transfer_repository.EXPORT_PAGE`) on a session of its own that
  lives as long as the response (`core/db.get_reading_session`), one chunk per event.
  Each page's transaction ends (rolled back) once the page is loaded and before its
  first chunk is sent, so a slow reader holds no pooled connection (review M10 task
  7b, R7b-2); paging by id needs no snapshot. A private row that came after the audit
  goes as "busy" (`CalendarExport.audited`).
- Redacted rows need `HERD_SECRET_KEY` for their opaque UID: without it a calendar's
  export leaves them out and says how many (`CalendarExport.omitted`, the header
  `X-Herd-Calendar-Omitted`), and a single redacted event is 503
  `calendar.secret_key_missing`. Never a plain copy.
"""

import uuid
from collections.abc import AsyncIterator, Sequence
from dataclasses import dataclass
from datetime import datetime

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.access import Action, Actor, can
from app.core.config import Settings
from app.core.errors import AppError
from app.core.principal import PrincipalType
from app.modules.audit.recorder import record_private_event_reads
from app.modules.calendars import sight
from app.modules.calendars.event_change import event_not_found
from app.modules.calendars.event_models import CalendarEvent
from app.modules.calendars.events import EventService
from app.modules.calendars.export_rows import Reader, Row, as_instance
from app.modules.calendars.export_rows import export_event as as_export
from app.modules.calendars.ical import writing
from app.modules.calendars.ical.drafts import ExportEvent
from app.modules.calendars.ical.opaque import key_from_secret
from app.modules.calendars.reminder_repository import ReminderRepository
from app.modules.calendars.service import CalendarService
from app.modules.calendars.sight import Sight
from app.modules.calendars.transfer_repository import TransferRepository


class SecretKeyMissing(AppError):
    status_code = 503
    code = "calendar.secret_key_missing"


@dataclass(frozen=True, slots=True)
class CalendarExport:
    calendar_id: uuid.UUID
    name: str
    reader: Reader
    omitted: int  # redacted rows left out (no `HERD_SECRET_KEY`)
    audited: frozenset[uuid.UUID] = frozenset()  # what admin power may show in full


def reader_of(actor: Actor, settings: Settings) -> Reader:
    secret = settings.secret_key.get_secret_value() if settings.secret_key else ""
    return Reader(str(actor.principal.id), key_from_secret(secret) if secret else None)


async def prepare_calendar(
    session: AsyncSession, actor: Actor, calendar_id: uuid.UUID, settings: Settings
) -> CalendarExport:
    """The calendar to export, once the caller may read it; what admin power shows of
    others' private events is audited here, before anything is sent."""
    calendar = await CalendarService(session).readable(actor, calendar_id)
    repo = TransferRepository(session, actor.org_id)
    reader = reader_of(actor, settings)
    private = await repo.private_rows(calendar.id, sight.attends_sql(actor))
    omitted, audited = 0, frozenset[uuid.UUID]()
    if sight.admin_power(actor):
        await record_private_event_reads(session, actor, private)
        audited = frozenset(event_id for event_id, _, _ in private)
    elif reader.key is None:
        omitted = len(private)
    name = calendar.name or await repo.space_name(calendar.space_id)
    return CalendarExport(calendar.id, name, reader, omitted, audited)


async def calendar_chunks(
    session: AsyncSession, actor: Actor, export: CalendarExport, now: datetime
) -> AsyncIterator[bytes]:
    """The calendar as an `.ics` file, chunk by chunk (`session`: the reading one)."""
    writer = writing.Writer(name=export.name, now=now)
    yield writer.head()
    repo = TransferRepository(session, actor.org_id)
    attends = sight.attends_sql(actor)
    after: uuid.UUID | None = None
    while page := await repo.series_page(export.calendar_id, attends, after):
        after = page[-1][0].id
        events = await _events(session, actor, page, export, now)
        await session.rollback()  # no transaction, no connection, while the reader reads
        for event in events:
            yield writer.event(event)
    await session.rollback()  # the query that found no further page opened one
    yield writer.end()


async def export_event(
    session: AsyncSession, actor: Actor, event_id: uuid.UUID, settings: Settings, now: datetime
) -> bytes:
    """One event as an `.ics` file: a series with its overrides, an override alone as
    a detached instance of its series (R7b-1)."""
    seen = await EventService(session).get(actor, event_id)
    event = seen.event
    reader = reader_of(actor, settings)
    if seen.sight is Sight.BUSY and reader.key is None:
        raise SecretKeyMissing()
    reads = await can(session, actor, Action.CALENDAR_READ, event.space_id)
    repo = TransferRepository(session, actor.org_id)
    if event.series_id is not None:
        built = await _build(session, actor, [(event, seen.attends)], [], reader, now, reads)
        series = await repo.series_row(event.series_id)
        wall = event.recurrence_id
        instance = as_instance(built[0], series, wall) if built and wall is not None else None
        if instance is None:
            raise event_not_found()  # a stored row that no longer reads
        return writing.event_ics(instance, now=now)
    overrides = await repo.overrides_of([event.id], sight.attends_sql(actor))
    built = await _build(session, actor, [(event, seen.attends)], overrides, reader, now, reads)
    await _audit_overrides(session, actor, overrides, reads)
    if not built:
        raise event_not_found()  # a stored series that no longer reads
    return writing.event_ics(built[0], now=now)


async def _events(
    session: AsyncSession,
    actor: Actor,
    page: Sequence[tuple[CalendarEvent, bool]],
    export: CalendarExport,
    now: datetime,
) -> list[ExportEvent]:
    repo = TransferRepository(session, actor.org_id)
    overrides = await repo.overrides_of([e.id for e, _ in page], sight.attends_sql(actor))
    return await _build(
        session, actor, page, overrides, export.reader, now, True, audited=export.audited
    )


async def _build(
    session: AsyncSession,
    actor: Actor,
    series: Sequence[tuple[CalendarEvent, bool]],
    overrides: Sequence[tuple[CalendarEvent, bool]],
    reader: Reader,
    now: datetime,
    reads: bool,
    *,
    audited: frozenset[uuid.UUID] | None = None,
) -> list[ExportEvent]:
    """Each series (with its overrides) as its reader sees it; what cannot be written
    for her is left out. `audited`: the rows admin power may show in full (None: all,
    audited by the caller)."""

    def seen(event: CalendarEvent, attends: bool) -> Sight:
        shown = sight.of(actor, event, reads=reads, attends=attends, named=True)
        if audited is not None and event.id not in audited:
            if sight.by_admin_power(actor, event, reads=reads, attends=attends, named=True):
                return Sight.BUSY  # private since the audit: not shown in full unaudited
        return shown

    rows = [(e, seen(e, a)) for e, a in series]
    parts = [(e, seen(e, a)) for e, a in overrides]
    return await build_rows(session, actor, rows, parts, reader, now)


async def build_rows(
    session: AsyncSession,
    actor: Actor,
    series: Sequence[tuple[CalendarEvent, Sight]],
    overrides: Sequence[tuple[CalendarEvent, Sight]],
    reader: Reader,
    now: datetime,
) -> list[ExportEvent]:
    """Each series (with its overrides) as judged for its reader (the caller's
    `sight.of`), written by `export_rows`: addresses for rows she sees in full, her
    own reminders as alarms; what cannot be written for her is left out. Shared by
    the export and the feeds (task 8a)."""
    built = await build_each(session, actor, series, overrides, reader, now)
    return [made for made in built if made is not None]


async def build_each(
    session: AsyncSession,
    actor: Actor,
    series: Sequence[tuple[CalendarEvent, Sight]],
    overrides: Sequence[tuple[CalendarEvent, Sight]],
    reader: Reader,
    now: datetime,
) -> list[ExportEvent | None]:
    """`build_rows`, one entry per series in order (None: not written for her)."""
    full = [e.id for e, s in [*series, *overrides] if s is Sight.FULL]
    repo = TransferRepository(session, actor.org_id)
    addresses = await repo.addresses_of(full)
    alarms = await _alarms(session, actor, [e.id for e, _ in series])
    by_series: dict[uuid.UUID, list[Row]] = {}
    for event, shown in overrides:
        if event.series_id is not None:
            by_series.setdefault(event.series_id, []).append(
                Row(event, shown, addresses.get(event.id, ()))
            )
    built: list[ExportEvent | None] = []
    for event, shown in series:
        row = Row(event, shown, addresses.get(event.id, ()))
        built.append(
            as_export(row, by_series.get(event.id, []), alarms.get(event.id, []), reader, now)
        )
    return built


async def _alarms(
    session: AsyncSession, actor: Actor, event_ids: list[uuid.UUID]
) -> dict[uuid.UUID, list[int]]:
    """The exporting person's own reminders of each row (an agent has none)."""
    if actor.principal.type != PrincipalType.USER:
        return {}
    return await ReminderRepository(session, actor.org_id).held(event_ids, actor.principal.id)


async def _audit_overrides(
    session: AsyncSession,
    actor: Actor,
    overrides: Sequence[tuple[CalendarEvent, bool]],
    reads: bool,
) -> None:
    by_power = [
        (e.id, e.space_id, e.calendar_id)
        for e, attends in overrides
        if sight.by_admin_power(actor, e, reads=reads, attends=attends, named=True)
    ]
    if by_power:
        await record_private_event_reads(session, actor, by_power)
