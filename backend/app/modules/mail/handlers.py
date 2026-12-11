"""Outbox handlers of mail (imported by `app/worker/handlers.py`)."""

from app.modules.mail import live
from app.worker.registry import handler

handler(live.TYPES, "mail_live")(live.publish)
