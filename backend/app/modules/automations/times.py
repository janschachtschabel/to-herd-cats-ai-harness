"""What an automation's run is told of the time (design 2026-12-30, S8): when its term
fired, in the automation's zone (else its owner's), and when the last run that ended
well did, so "what changed since last time" has an answer (`list_tree`,
`search_tickets`: `changed_since`). And the time now, as a run may have waited
days for an answer."""

import uuid
from datetime import datetime
from zoneinfo import ZoneInfo

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.clock import SYSTEM_CLOCK, Clock
from app.modules.automations.repository import AutomationRepository
from app.modules.automations.times_repository import TimesRepository
from app.modules.calendars import zones
from app.modules.users.repository import UserRepository

FIRST = "No run of this automatic task ended well in the 90 days before."  # its log's age
CLOCK: Clock = SYSTEM_CLOCK
LAST = "Its last run that ended well began at {at}: what changed since then is new to you."


async def of_run(session: AsyncSession, org_id: uuid.UUID, run_id: uuid.UUID) -> str | None:
    """None: no automation's run, or its automation is gone."""
    repo = AutomationRepository(session, org_id)
    firing = await repo.firing_of(run_id)
    automation = await repo.get(firing.automation_id) if firing is not None else None
    if firing is None or automation is None:
        return None
    owner = await UserRepository(session).get(org_id, automation.owner_user_id)
    zone = automation.time_zone or (owner.time_zone if owner is not None else None)
    if zone is None or zone not in zones.names():
        zone = "UTC"
    due, now = (at.astimezone(ZoneInfo(zone)) for at in (firing.fired_at, CLOCK.now()))
    before = await TimesRepository(session, org_id).last_completed(automation.id, firing.fired_at)
    last = LAST.format(at=before.isoformat(timespec="seconds")) if before else FIRST
    return f"This task started on {_said(due)}. It is now {_said(now)} ({zone}). {last}"


def _said(at: datetime) -> str:
    return f"{at:%A}, {at.isoformat(timespec='minutes')}"
