"""The semantic index's gauges (plan M5 rest, task 11), read from the database by every
worker on the due loop's timer (`DueLoop.update_metrics`), so every worker reports the
same values (take the max). Registered by the first due loop of a process
(`index_gauges()`), never on import. No labels.

- `herd_index_backlog`: index jobs waiting, of every generation.
- `herd_index_lag_seconds`: how long the longest waiting job a loop could claim now (due,
  no lease running) has been due; 0 with none, and 0 in maintenance (`index_lag_held`).
  A worker without the model claims nothing: the lag then grows.
"""

from dataclasses import dataclass
from datetime import datetime

from prometheus_client import Gauge
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.metrics import REGISTRY
from app.modules.search.index_repository import IndexRepository


@dataclass(frozen=True, slots=True)
class IndexGauges:
    backlog: Gauge
    lag: Gauge


_gauges: IndexGauges | None = None


def index_gauges() -> IndexGauges:
    global _gauges  # noqa: PLW0603 -- one registration per process
    if _gauges is None:
        _gauges = IndexGauges(
            backlog=Gauge(
                "herd_index_backlog",
                "Jobs of the semantic index waiting (from the database).",
                registry=REGISTRY,
                multiprocess_mode="livemax",
            ),
            lag=Gauge(
                "herd_index_lag_seconds",
                "How long the longest waiting job of the semantic index a worker could take "
                "now has been due; 0 with none and in maintenance (from the database).",
                registry=REGISTRY,
                multiprocess_mode="livemax",
            ),
        )
    return _gauges


async def update_index_gauges(session: AsyncSession, now: datetime) -> None:
    repository = IndexRepository(session)
    gauges = index_gauges()
    gauges.backlog.set(await repository.backlog())
    due = await repository.oldest_due(now)
    gauges.lag.set(max((now - due).total_seconds(), 0.0) if due is not None else 0.0)


def index_lag_held() -> None:
    index_gauges().lag.set(0)
