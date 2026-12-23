"""The conversion's gauges (plan M5 rest, decision 11), read from the database by every
worker on the due loop's timer (`DueLoop.update_metrics`), so every worker reports the
same values (take the max). Registered by the first due loop of a process
(`conversion_gauges()`), never on import: an API process must not export a lag of 0
that hides one no worker sees. No labels; the lane `text` alone, which the worker
converts (`conversion/lanes.py`): a file waiting in the lane `docling` is no lag of it.

- `herd_conversion_backlog`: attachments waiting for their conversion (`queued`).
- `herd_conversion_lag_seconds`: how long the longest waiting row a loop could claim now
  (due, no lease running) has been due; 0 with none, and 0 in maintenance, when the
  loop waits on purpose (`conversion_lag_held`).
"""

from dataclasses import dataclass
from datetime import datetime

from prometheus_client import Gauge
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.metrics import REGISTRY
from app.modules.wiki.conversion_repository import ConversionRepository


@dataclass(frozen=True, slots=True)
class ConversionGauges:
    backlog: Gauge
    lag: Gauge


_gauges: ConversionGauges | None = None


def conversion_gauges() -> ConversionGauges:
    """The gauges, registered on first use."""
    global _gauges  # noqa: PLW0603 -- one registration per process
    if _gauges is None:
        _gauges = ConversionGauges(
            backlog=Gauge(
                "herd_conversion_backlog",
                "Attachments waiting for their conversion to Markdown (from the database).",
                registry=REGISTRY,
                multiprocess_mode="livemax",
            ),
            lag=Gauge(
                "herd_conversion_lag_seconds",
                "How long the longest waiting attachment the conversion loop could take now "
                "has been due; 0 with none and in maintenance (from the database).",
                registry=REGISTRY,
                multiprocess_mode="livemax",
            ),
        )
    return _gauges


async def update_conversion_gauges(session: AsyncSession, now: datetime) -> None:
    repository = ConversionRepository(session)
    gauges = conversion_gauges()
    gauges.backlog.set(await repository.backlog())
    due = await repository.oldest_due(now)
    gauges.lag.set(max((now - due).total_seconds(), 0.0) if due is not None else 0.0)


def conversion_lag_held() -> None:
    """In maintenance the loop waits on purpose: nothing is late, so the lag reads 0;
    the backlog keeps its last value."""
    conversion_gauges().lag.set(0)
