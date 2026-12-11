"""Retention of reminder notifications (module review M10a, A-6; period in
`core/retention.py`, rule `notification`): a reminder writes one notification per person
and occurrence, so a daily series would pile them up while it lives. The due loop's
cleanup removes those whose occurrence began longer ago than the period, in batches,
across organisations (a row past its period is no one's). Every other notification
stays: the person's own inbox."""

from datetime import datetime

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.repository import locked_batch
from app.modules.messaging.notification_models import Notification, NotificationReason


async def delete_reminders_before(session: AsyncSession, cutoff: datetime, limit: int) -> int:
    """Up to `limit` reminder notifications whose occurrence began before `cutoff`;
    rows another worker is deleting are skipped. The predicate is the partial index
    `uq_notification_calendar_event_occurrence`'s (`calendar_event_id IS NOT NULL`), so
    the batch walks the calendar notifications only. How many."""
    doomed = locked_batch(
        select(Notification.id)
        .where(
            Notification.calendar_event_id.is_not(None),
            Notification.reason == NotificationReason.EVENT_REMINDER,
            Notification.occurs_at < cutoff,
        )
        .limit(limit)
        .with_for_update(skip_locked=True),
        "doomed_reminder_notices",
    )
    stmt = delete(Notification).where(Notification.id == doomed.c.id)
    return int((await session.execute(stmt)).rowcount)  # type: ignore[attr-defined]
