"""Free/busy and the free-slot search (plan M10 task 5). Both are reads with a body
(the people asked for), so POST; they write no content and are outside the write limit
(`tests/test_write_limit_routes.py`), bounded by their own count instead (60 queries in
10 minutes per asker, `freebusy.py`)."""

from datetime import timedelta

from fastapi import APIRouter

from app.modules.auth.deps import ActorDep, SessionDep
from app.modules.calendars import freebusy
from app.modules.calendars.availability_schemas import (
    BusyOut,
    FreeBusyIn,
    FreeBusyOut,
    FreeSlotsIn,
    FreeSlotsOut,
    PersonBusyOut,
)
from app.modules.calendars.slot_search import SlotQuery, find_slots
from app.modules.calendars.slots import DEFAULT_HOURS, WorkingHours

availability = APIRouter(prefix="/calendar", tags=["calendars"])


@availability.post("/freebusy", response_model=FreeBusyOut)
async def ask_free_busy(body: FreeBusyIn, actor: ActorDep, session: SessionDep) -> FreeBusyOut:
    """Each person's busy times in `[start, end)`: instants only, merged and rounded
    outward to 5 minutes; agents always free, ids the asker may not find left out,
    people whose calendar is too dense to compute named in `not_computable`;
    `except_event` (with `except_occurrence`, one occurrence of a series), the event
    being changed, left out when the asker sees it in full.
    `directory.read` (403), at most 50 people and 62 days (422), 60 queries in 10
    minutes (429 `calendar.freebusy_limited`)."""
    found = await freebusy.busy(
        session,
        actor,
        body.people,
        body.start,
        body.end,
        except_event=body.except_event,
        except_occurrence=body.except_occurrence,
    )
    return FreeBusyOut(
        people=[
            PersonBusyOut(person_id=person, busy=[BusyOut.of(i) for i in spans])
            for person, spans in found.busy.items()
        ],
        not_computable=found.not_computable,
    )


@availability.post("/free-slots", response_model=FreeSlotsOut)
async def find_free_slots(body: FreeSlotsIn, actor: ActorDep, session: SessionDep) -> FreeSlotsOut:
    """Slots of `duration_minutes` where every person asked is free, within the working
    hours (standard Monday to Friday, 9 to 17, in `time_zone`, else the asker's own,
    else UTC), the earliest first; the same checks and count as free/busy. People
    whose calendar is too dense to compute are left out and named in
    `not_considered`."""
    hours = DEFAULT_HOURS
    if body.hours is not None:
        hours = WorkingHours(
            days=frozenset(body.hours.days), start=body.hours.start, end=body.hours.end
        )
    query = SlotQuery(
        people=body.people,
        start=body.start,
        end=body.end,
        duration=timedelta(minutes=body.duration_minutes),
        zone=body.time_zone,
        hours=hours,
        limit=body.limit,
        cursor=body.cursor,
        except_event=body.except_event,
        except_occurrence=body.except_occurrence,
    )
    page = await find_slots(session, actor, query)
    return FreeSlotsOut(
        items=[BusyOut.of(i) for i in page.slots],
        next_cursor=page.cursor,
        not_considered=page.not_considered,
    )
