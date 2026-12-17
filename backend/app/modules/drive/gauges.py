"""Drive's gauge (plan M11 task 21; spec 12.3), read from the database by every worker on
the due loop's timer (`DueLoop.update_metrics`), so every worker reports the same values
(take the max). Registered by the first due loop of a process (`drive_gauges()`), never
on import. Labels are states only, never ids or names (I1).

- `herd_drive_accounts{state}`: Drive connections by the state people are shown
  (`active`, `needs_reconnect`, `paused`).
"""

from dataclasses import dataclass

from prometheus_client import Gauge
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.metrics import REGISTRY
from app.modules.drive.gauge_repository import DriveGaugeRepository
from app.modules.drive.models import AccountState


@dataclass(frozen=True, slots=True)
class DriveGauges:
    accounts: Gauge


_gauges: DriveGauges | None = None


def drive_gauges() -> DriveGauges:
    """The gauge, registered on first use."""
    global _gauges  # noqa: PLW0603 -- one registration per process
    if _gauges is None:
        _gauges = DriveGauges(
            accounts=Gauge(
                "herd_drive_accounts",
                "Google Drive connections by state: active, needs_reconnect (waiting for "
                "a consent, Google refused the access or its app went), paused (the "
                "switch or its person) (from the database).",
                ["state"],
                registry=REGISTRY,
                multiprocess_mode="livemax",
            )
        )
    return _gauges


async def update_drive_gauges(session: AsyncSession) -> None:
    states = await DriveGaugeRepository(session).accounts_by_state()
    gauge = drive_gauges().accounts
    for state in AccountState:
        gauge.labels(state=state.value).set(states.get(state.value, 0))
