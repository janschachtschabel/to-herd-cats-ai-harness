"""Importing and exporting iCalendar files (plan M10 task 7b, decision 10).

An import is the `.ics` file as the raw request body; its body limit is
`HERD_CALENDAR_IMPORT_MAX_BYTES` (`web/public.body_limits`, and the spool here, 413
`calendar.import_too_large`). The rights are checked first, then this request's
transaction ends, so no pooled connection waits while the file arrives, is scanned
(`core/virus_scan.py`) and read in a child process (`ical_bounded`); the import itself
is one transaction, the request's own.
"""

import uuid
from typing import Any

from fastapi import APIRouter, Request
from fastapi.responses import Response, StreamingResponse
from pydantic import BaseModel

from app.core import virus_scan
from app.core.clock import SYSTEM_CLOCK
from app.core.config import get_settings
from app.core.downloads import content_disposition
from app.core.uploads import spool
from app.modules.auth.deps import ActorDep, ReadingSessionDep, SessionDep
from app.modules.auth.write_limits import UPLOAD
from app.modules.calendars import exporting, ical_bounded, import_gate, importing

calendar_transfer = APIRouter(prefix="/calendars/{calendar_id}", tags=["calendar transfer"])

_ICS_BODY = {
    "requestBody": {
        "required": True,
        "content": {"text/calendar": {"schema": {"type": "string", "format": "binary"}}},
    }
}


class CalendarImportResultOut(BaseModel):
    """`created`: events made; `updated`: events the file wrote over (matched by UID);
    `unchanged`: events the file names as they are. `skipped`: what was left out, by
    code (`ical.*`), each counted once per event (or override, or value) it concerns."""

    created: int
    updated: int
    unchanged: int
    skipped: dict[str, int]

    @classmethod
    def of(cls, result: importing.ImportResult) -> "CalendarImportResultOut":
        return cls(
            created=result.created,
            updated=result.updated,
            unchanged=result.unchanged,
            skipped=dict(sorted(result.skipped.items())),
        )


@calendar_transfer.post(
    "/import", response_model=CalendarImportResultOut, openapi_extra=_ICS_BODY, dependencies=UPLOAD
)
async def import_calendar(
    calendar_id: uuid.UUID, request: Request, actor: ActorDep, session: SessionDep
) -> CalendarImportResultOut:
    """Events from an `.ics` file (`calendar.moderate`): matched by UID, at most 5,000;
    422 `calendar.import_too_costly` for a file that takes more to read than an import
    may spend (nothing is written); 429 `calendar.import_busy` with `Retry-After` while
    other imports fill the process's slots and queue."""
    settings = get_settings()
    zone = (await importing.importable(session, actor, calendar_id)).time_zone
    await session.commit()  # the caller's transaction: no pooled connection held from here
    limit = settings.calendar_import_max_bytes
    with await spool(request.stream(), limit, code="calendar.import_too_large") as body:
        await virus_scan.scan(settings, body.chunks())
        data = b"".join([chunk async for chunk in body.chunks()])
    parsed = await ical_bounded.parse_bounded(
        data,
        default_zone=zone,
        limit=importing.MAX_EVENTS,
        cpu_seconds=settings.calendar_parse_cpu_seconds,
    )
    async with import_gate.writing().slot():  # waits holding no connection
        result = await importing.import_ics(session, actor, calendar_id, parsed)
    return CalendarImportResultOut.of(result)


event_export = APIRouter(prefix="/events", tags=["calendar transfer"])

_ICS = "text/calendar; charset=utf-8"
_DOWNLOAD = {"X-Content-Type-Options": "nosniff", "Cache-Control": "private, no-cache"}
_ICS_ANSWER: dict[int | str, dict[str, Any]] = {200: {"content": {"text/calendar": {}}}}


@calendar_transfer.get("/export.ics", response_class=StreamingResponse, responses=_ICS_ANSWER)
async def export_calendar(
    calendar_id: uuid.UUID, actor: ActorDep, session: SessionDep, reading: ReadingSessionDep
) -> StreamingResponse:
    """The calendar as an `.ics` file (`calendar.read`), streamed: private events of
    others as "busy" only (under a UID made for the reader); without HERD_SECRET_KEY
    those are left out and `X-Herd-Calendar-Omitted` says how many."""
    export = await exporting.prepare_calendar(session, actor, calendar_id, get_settings())
    headers = {
        **_DOWNLOAD,
        "Content-Disposition": content_disposition("attachment", f"{export.name}.ics"),
        "X-Herd-Calendar-Omitted": str(export.omitted),
    }
    chunks = exporting.calendar_chunks(reading, actor, export, SYSTEM_CLOCK.now())
    return StreamingResponse(chunks, media_type=_ICS, headers=headers)


@event_export.get("/{event_id}.ics", response_class=Response, responses=_ICS_ANSWER)
async def export_event(event_id: uuid.UUID, actor: ActorDep, session: SessionDep) -> Response:
    """The event as an `.ics` file (a series with its overrides; an override always
    alone, as one occurrence of its series: the series' UID and its RECURRENCE-ID):
    to pass on to an address outside the system. 503
    `calendar.secret_key_missing` for one seen only as "busy" without HERD_SECRET_KEY."""
    data = await exporting.export_event(
        session, actor, event_id, get_settings(), SYSTEM_CLOCK.now()
    )
    headers = {**_DOWNLOAD, "Content-Disposition": content_disposition("attachment", "event.ics")}
    return Response(data, media_type=_ICS, headers=headers)
