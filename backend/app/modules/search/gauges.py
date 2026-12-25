"""The semantic index's gauges (plan M5 rest, task 11), read from the database by every
worker on the due loop's timer (`DueLoop.update_metrics`), so every worker reports the
same values (take the max). Registered by the first due loop of a process
(`index_gauges()`), never on import. No labels.

- `herd_index_backlog`: index jobs waiting, of the generation in use and the one being
  built (also those of sources it gave up).
- `herd_index_lag_seconds`: how long the longest waiting job of a generation in use that
  the fixed model built has been due (no lease running); 0 with none, in maintenance
  (`index_lag_held`) and where no model is wanted (`embedder.wanted`: this installation
  searches full text on purpose). A generation being built is no lag: it takes what it
  takes, and the one before serves meanwhile (review M5 RA11-7). A worker whose model
  does not load claims nothing: the lag then grows, also that of a generation an earlier
  model built and nothing replaces (a `HERD_MODEL_DIR` nobody fetched the new files
  into).
"""

from dataclasses import dataclass
from datetime import datetime

from prometheus_client import Gauge
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.metrics import REGISTRY
from app.modules.search import model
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
                "How long the longest waiting job of the semantic index in use has been due; "
                "0 with none, without a model's directory and in maintenance (from the "
                "database).",
                registry=REGISTRY,
                multiprocess_mode="livemax",
            ),
        )
    return _gauges


async def update_index_gauges(session: AsyncSession, now: datetime, *, semantic: bool) -> None:
    """`semantic`: this installation names a model's directory."""
    repository = IndexRepository(session)
    gauges = index_gauges()
    gauges.backlog.set(await repository.backlog())
    if not semantic:
        index_lag_held()
        return
    due = await repository.oldest_due(now, model.NAME, model.EARLIER)
    gauges.lag.set(max((now - due).total_seconds(), 0.0) if due is not None else 0.0)


def index_lag_held() -> None:
    index_gauges().lag.set(0)
