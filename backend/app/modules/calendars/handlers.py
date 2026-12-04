"""Outbox handlers of the calendars (imported by `app/worker/handlers.py`)."""

from app.modules.calendars import live, notifications
from app.modules.calendars.event_writes import CREATED, DELETED, UPDATED
from app.modules.calendars.invitation_effects import INVITED, RESPONDED
from app.modules.calendars.sync import marks, withdrawal
from app.worker.registry import handler

handler(live.TYPES, "calendar_live")(live.publish)
handler((INVITED,), "calendar_invited")(notifications.on_invited)
handler((RESPONDED,), "calendar_replied")(notifications.on_responded)
handler((CREATED, UPDATED, DELETED, RESPONDED), "calendar_sync_mark")(marks.on_change)
handler((withdrawal.WITHDRAWN,), "calendar_sync_wake")(withdrawal.wake)
