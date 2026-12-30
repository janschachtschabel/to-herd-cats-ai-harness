"""The SQL of `times.py`: when an automation last ran to a good end."""

import uuid
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.agents.run_models import Run, StopReason
from app.modules.automations.models import AutomationFiring


class TimesRepository:
    def __init__(self, session: AsyncSession, org_id: uuid.UUID) -> None:
        self.session = session
        self.org_id = org_id

    async def last_completed(self, automation_id: uuid.UUID, before: datetime) -> datetime | None:
        """When the newest term before `before` fired whose run ended `completed`."""
        stmt = (
            select(AutomationFiring.fired_at)
            .join(Run, Run.id == AutomationFiring.run_id)
            .where(
                AutomationFiring.org_id == self.org_id,
                AutomationFiring.automation_id == automation_id,
                AutomationFiring.fired_at < before,
                Run.stop_reason == StopReason.COMPLETED,
            )
            .order_by(AutomationFiring.fired_at.desc())
            .limit(1)
        )
        return await self.session.scalar(stmt)
