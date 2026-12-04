"""Routes of one's reminders of an event (plan M10 task 6): content writes, counted
(`auth/write_limits.COUNTED`, at the router's inclusion)."""

import uuid

from fastapi import APIRouter

from app.modules.auth.deps import ActorDep, SessionDep
from app.modules.calendars.reminder_schemas import RemindersIn, RemindersOut
from app.modules.calendars.reminders import ReminderService

reminders = APIRouter(prefix="/events/{event_id}", tags=["calendar events"])


@reminders.get("/reminders", response_model=RemindersOut)
async def my_reminders(event_id: uuid.UUID, actor: ActorDep, session: SessionDep) -> RemindersOut:
    """One's reminders of the event (one of one's lists' events: organised, invited
    to, or in a space one belongs to; 404 `event.not_found` otherwise)."""
    return RemindersOut(minutes=await ReminderService(session).mine(actor, event_id))


@reminders.put("/reminders", response_model=RemindersOut)
async def set_reminders(
    event_id: uuid.UUID, body: RemindersIn, actor: ActorDep, session: SessionDep
) -> RemindersOut:
    """Sets one's reminders of the event at the event's version read (409
    `event.version_conflict`), which stays as it is; on a series they reach the
    overrides where one's reminders were the series'."""
    minutes = await ReminderService(session).set(
        actor, event_id, body.minutes, version=body.version
    )
    return RemindersOut(minutes=minutes)
