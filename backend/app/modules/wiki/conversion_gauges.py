"""The conversion's gauges (plan M5 rest, decision 11), read from the database by every
worker on the due loop's timer (`DueLoop.update_metrics`), so every worker reports the
same values (take the max). Registered by the first due loop of a process
(`conversion_gauges()`), never on import: an API process must not export a lag of 0
that hides one no worker sees. No labels; the first two are the lane `text`, which the
worker converts (`conversion/lanes.py`), the other two the lane `docling`, read by the
worker as well: a role `convert` that does not run could not say that files wait for it.

- `herd_conversion_backlog`: attachments waiting for their conversion (`queued`).
- `herd_conversion_lag_seconds`: how long the longest waiting row a loop could claim now
  (due, no lease running) has been due; 0 with none, and 0 in maintenance, when the
  loop waits on purpose (`conversion_lag_held`).
- `herd_conversion_docling_backlog`, `herd_conversion_docling_lag_seconds`: the same of
  PDF and Office files, waiting for the role `convert`. With HERD_CONVERT_DOCLING off
  their lag is 0 too (review M5 MB5-2): what waits then waits on purpose, and an alert
  could never end. The backlog still counts it.
"""

from dataclasses import dataclass
from datetime import datetime

from prometheus_client import Gauge
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.metrics import REGISTRY
from app.modules.conversion.lanes import Lane
from app.modules.wiki.conversion_repository import ConversionRepository


@dataclass(frozen=True, slots=True)
class ConversionGauges:
    backlog: Gauge
    lag: Gauge
    docling_backlog: Gauge
    docling_lag: Gauge


_gauges: ConversionGauges | None = None


def _gauge(name: str, words: str) -> Gauge:
    return Gauge(name, words, registry=REGISTRY, multiprocess_mode="livemax")


def conversion_gauges() -> ConversionGauges:
    """The gauges, registered on first use."""
    global _gauges  # noqa: PLW0603 -- one registration per process
    if _gauges is None:
        _gauges = ConversionGauges(
            backlog=_gauge(
                "herd_conversion_backlog",
                "Attachments waiting for their conversion to Markdown (from the database).",
            ),
            lag=_gauge(
                "herd_conversion_lag_seconds",
                "How long the longest waiting attachment the conversion loop could take now "
                "has been due; 0 with none and in maintenance (from the database).",
            ),
            docling_backlog=_gauge(
                "herd_conversion_docling_backlog",
                "PDF and Office attachments waiting for the role convert (from the database).",
            ),
            docling_lag=_gauge(
                "herd_conversion_docling_lag_seconds",
                "How long the longest waiting PDF or Office attachment the role convert could "
                "take now has been due; 0 with none, in maintenance and while HERD_CONVERT_DOCLING "
                "is off (from the database).",
            ),
        )
    return _gauges


async def update_conversion_gauges(session: AsyncSession, now: datetime) -> None:
    repository = ConversionRepository(session)
    gauges = conversion_gauges()
    docling = get_settings().convert_docling
    for lane, backlog, lag, served in (
        (Lane.TEXT, gauges.backlog, gauges.lag, True),
        (Lane.DOCLING, gauges.docling_backlog, gauges.docling_lag, docling),
    ):
        backlog.set(await repository.backlog(lane))
        due = await repository.oldest_due(now, lane) if served else None
        lag.set(max((now - due).total_seconds(), 0.0) if due is not None else 0.0)


def conversion_lag_held() -> None:
    """In maintenance the loop waits on purpose: nothing is late, so the lag reads 0;
    the backlog keeps its last value."""
    conversion_gauges().lag.set(0)
    conversion_gauges().docling_lag.set(0)
