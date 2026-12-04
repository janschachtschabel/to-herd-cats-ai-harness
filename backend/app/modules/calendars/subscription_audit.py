"""The audit of a calendar subscription's changes (plan M10 task 8b): ids and field
names only, never the address. Shared by the subscription service and the calendar
service (archiving a subscription's calendar ends the subscription, R8b-3)."""

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.actor import Actor
from app.modules.audit.recorder import record
from app.modules.calendars.subscription_models import CalendarSubscription


async def audit_subscription(
    session: AsyncSession,
    actor: Actor,
    action: str,
    subscription: CalendarSubscription,
    fields: list[str] | None = None,
) -> None:
    details: dict[str, object] = {
        "space_id": str(subscription.space_id),
        "calendar_id": str(subscription.calendar_id),
    }
    if fields is not None:
        details["fields"] = fields
    await record(session, actor, action, "calendar_subscription", subscription.id, details)
