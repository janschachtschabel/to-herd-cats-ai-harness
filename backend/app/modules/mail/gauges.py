"""Gauges of mail (plan M11 task 15b; spec 12.3), read from the database by every worker
on the due loop's timer (`DueLoop.update_metrics`), so every worker reports the same
values (take the max). Registered by the first due loop of a process (`mail_gauges()`),
never on import: an API process must not export a lag of 0 that hides one no worker
works off. Labels are states only, never ids, hosts or addresses (I1).

- `herd_mailboxes{state}`: mailboxes by state (`active`, `failing`,
  `needs_reconnect`, `paused`);
- `herd_mail_poll_lag_seconds`: how long the longest waiting team mailbox whose intake
  is on has been due to be polled without a worker taking it (0 without one).
"""

from dataclasses import dataclass
from datetime import datetime

from prometheus_client import Gauge
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.metrics import REGISTRY
from app.modules.mail.gauge_repository import MailGaugeRepository
from app.modules.mail.models import MailboxState


@dataclass(frozen=True, slots=True)
class MailGauges:
    mailboxes: Gauge
    poll_lag: Gauge


_gauges: MailGauges | None = None


def mail_gauges() -> MailGauges:
    """The gauges, registered on first use."""
    global _gauges  # noqa: PLW0603 -- one registration per process
    if _gauges is None:
        _gauges = MailGauges(
            mailboxes=Gauge(
                "herd_mailboxes",
                "Mailboxes by state: active, failing (a poll of its intake failed), "
                "needs_reconnect (the server refused the access), paused (the switch, its "
                "person or five failures in a row) (from the database).",
                ["state"],
                registry=REGISTRY,
                multiprocess_mode="livemax",
            ),
            poll_lag=Gauge(
                "herd_mail_poll_lag_seconds",
                "How long the longest waiting team mailbox whose intake is on has been due "
                "to be polled without a worker taking it (0 without one; from the "
                "database).",
                registry=REGISTRY,
                multiprocess_mode="livemax",
            ),
        )
    return _gauges


async def update_mail_gauges(session: AsyncSession, now: datetime) -> None:
    """The gauges, read at `now` (the due loop's clock)."""
    repo = MailGaugeRepository(session)
    states = await repo.mailboxes_by_state()
    due = await repo.oldest_poll_due(now)
    gauges = mail_gauges()
    for state in MailboxState:
        gauges.mailboxes.labels(state=state.value).set(states.get(state.value, 0))
    gauges.poll_lag.set(max((now - due).total_seconds(), 0.0) if due is not None else 0.0)


def mail_lag_held() -> None:
    """In maintenance the intake waits on purpose: nothing is late, so the lag reads 0;
    the counts keep their last values."""
    mail_gauges().poll_lag.set(0)
