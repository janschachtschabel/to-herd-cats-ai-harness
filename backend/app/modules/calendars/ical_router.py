"""Importing and exporting iCalendar files (plan M10 task 7b, decision 10).

An import is the `.ics` file as the raw request body; its body limit is
`HERD_CALENDAR_IMPORT_MAX_BYTES` (`web/public.body_limits`, and the spool here, 413
`calendar.import_too_large`). The rights are checked first, then this request's
transaction ends, so no pooled connection waits while the file arrives, is scanned
(`core/virus_scan.py`) and read in a child process (`ical_bounded`); the import itself
is one transaction, the request's own.
"""

import uuid

from fastapi import APIRouter, Request
from pydantic import BaseModel

from app.core import virus_scan
from app.core.config import get_settings
from app.core.uploads import spool
from app.modules.auth.deps import ActorDep, SessionDep
from app.modules.auth.write_limits import UPLOAD
from app.modules.calendars import ical_bounded, importing

calendar_transfer = APIRouter(prefix="/calendars/{calendar_id}", tags=["calendar transfer"])

_ICS_BODY = {
    "requestBody": {
        "required": True,
        "content": {"text/calendar": {"schema": {"type": "string", "format": "binary"}}},
    }
}


class ImportResultOut(BaseModel):
    """`created`: events made; `updated`: events the file wrote over (matched by UID);
    `unchanged`: events the file names as they are. `skipped`: what was left out, by
    code (`ical.*`), each counted once per event (or override, or value) it concerns."""

    created: int
    updated: int
    unchanged: int
    skipped: dict[str, int]

    @classmethod
    def of(cls, result: importing.ImportResult) -> "ImportResultOut":
        return cls(
            created=result.created,
            updated=result.updated,
            unchanged=result.unchanged,
            skipped=dict(sorted(result.skipped.items())),
        )


@calendar_transfer.post(
    "/import", response_model=ImportResultOut, openapi_extra=_ICS_BODY, dependencies=UPLOAD
)
async def import_calendar(
    calendar_id: uuid.UUID, request: Request, actor: ActorDep, session: SessionDep
) -> ImportResultOut:
    """Events from an `.ics` file (`calendar.moderate`): matched by UID, at most 5,000;
    422 `calendar.import_too_costly` for a file that takes more to read than an import
    may spend (nothing is written)."""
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
    return ImportResultOut.of(await importing.import_ics(session, actor, calendar_id, parsed))
