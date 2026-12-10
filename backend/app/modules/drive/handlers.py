"""Outbox handlers of Drive (imported by `app/worker/handlers.py`)."""

from app.modules.drive import live
from app.worker.registry import handler

handler(live.TYPES, "drive_live")(live.publish)
