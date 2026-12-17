"""What Drive's gauge reads (plan M11 task 21): counts across every organisation, never a
row's content (`gauges.py`)."""

from collections.abc import Mapping

from sqlalchemy import case, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.drive.models import AccountState, DriveAccount


class DriveGaugeRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def accounts_by_state(self) -> Mapping[str, int]:
        """Connections by the state people are shown (`DriveAccount.shown_state`):
        paused wins; one without its connector waits for a new consent."""
        shown = case(
            (DriveAccount.state == AccountState.PAUSED, AccountState.PAUSED.value),
            (DriveAccount.connector_id.is_(None), AccountState.NEEDS_RECONNECT.value),
            else_=DriveAccount.state,
        )
        rows = await self.session.execute(select(shown, func.count()).group_by(shown))
        return {str(state): int(count) for state, count in rows.all()}
