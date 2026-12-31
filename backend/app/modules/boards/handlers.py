"""Outbox handlers of the boards (imported by `app/worker/handlers.py`)."""

from app.modules.boards import live
from app.worker.registry import handler

handler(live.TYPES, "board_live")(live.publish)
