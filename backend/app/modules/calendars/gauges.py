"""Gauges of the calendar (plan M10 task 21; spec 12.3), read from the database by every
worker on the due loop's timer (`DueLoop.update_metrics`), so every worker reports the
same values (take the max). Registered by the first due loop of a process
(`calendar_gauges()`), never on import: an API process must not export a lag of 0 that
hides one no worker works off. Labels are states only, never ids or content.

- `herd_calendar_accounts{provider,state}`: linked calendar accounts by provider
  (`google`, `caldav`) and state (`active`, `needs_reconnect`, `failing`, `paused`):
  `HerdCalendarSyncFailing` reads the lasting state from it (review R21-1);
- `herd_calendar_links_too_large`: linked calendars no longer read because they hold
  more than 20,000 events (or their listing passed the byte cap);
- `herd_calendar_sync_lag_seconds`: how long the longest waiting account a sync loop
  could claim has been due (0 without one): `HerdCalendarSyncLag`;
- `herd_calendar_reminder_lag_seconds`: how long the longest waiting reminder has been
  due (0 without one): `HerdCalendarRemindersLate`.
"""

from dataclasses import dataclass
from datetime import datetime

from prometheus_client import Gauge
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.metrics import REGISTRY
from app.modules.calendars.gauge_repository import CalendarGaugeRepository
from app.modules.calendars.sync.models import AccountState, Provider


@dataclass(frozen=True, slots=True)
class CalendarGauges:
    accounts: Gauge
    links_too_large: Gauge
    sync_lag: Gauge
    reminder_lag: Gauge


_gauges: CalendarGauges | None = None


def calendar_gauges() -> CalendarGauges:
    """The gauges, registered on first use."""
    global _gauges  # noqa: PLW0603 -- one registration per process
    if _gauges is None:
        _gauges = CalendarGauges(
            accounts=Gauge(
                "herd_calendar_accounts",
                "Linked calendar accounts by provider (google, caldav) and state: active, "
                "needs_reconnect "
                "(the provider refused the access), failing (failed five times in a row), "
                "paused (by the person, the switch or her standing) (from the database).",
                ["provider", "state"],
                registry=REGISTRY,
                multiprocess_mode="livemax",
            ),
            links_too_large=Gauge(
                "herd_calendar_links_too_large",
                "Linked calendars no longer read because they passed 20,000 events or "
                "the listing's byte cap (from the database).",
                registry=REGISTRY,
                multiprocess_mode="livemax",
            ),
            sync_lag=Gauge(
                "herd_calendar_sync_lag_seconds",
                "How long the longest waiting linked calendar account has been due to be "
                "synced without a worker taking it (0 without one; from the database).",
                registry=REGISTRY,
                multiprocess_mode="livemax",
            ),
            reminder_lag=Gauge(
                "herd_calendar_reminder_lag_seconds",
                "How long the longest waiting event reminder has been due to be fired "
                "(0 without one; from the database).",
                registry=REGISTRY,
                multiprocess_mode="livemax",
            ),
        )
    return _gauges


async def update_calendar_gauges(session: AsyncSession, now: datetime) -> None:
    """The gauges, read at `now` (the due loop's clock)."""
    repo = CalendarGaugeRepository(session)
    states = await repo.accounts_by_state()
    too_large = await repo.links_too_large()
    sync_due = await repo.oldest_sync_due(now)
    reminder_due = await repo.oldest_reminder_due(now)
    gauges = calendar_gauges()
    for provider in Provider:
        for state in AccountState:
            count = states.get((provider.value, state.value), 0)
            gauges.accounts.labels(provider=provider.value, state=state.value).set(count)
    gauges.links_too_large.set(too_large)
    gauges.sync_lag.set(_waited(now, sync_due))
    gauges.reminder_lag.set(_waited(now, reminder_due))


def calendar_lags_held() -> None:
    """In maintenance the loops wait on purpose: nothing is late (review R21-8), so the
    lags read 0 and their alerts stay quiet; the counts keep their last values."""
    gauges = calendar_gauges()
    gauges.sync_lag.set(0)
    gauges.reminder_lag.set(0)


def _waited(now: datetime, since: datetime | None) -> float:
    return max((now - since).total_seconds(), 0.0) if since is not None else 0.0
