"""The semantic index's metrics (plan M5 rest, task 11): the counter's outcomes there from
the start, the two gauges the due loop reads (0 lag in maintenance), and the alert naming
metrics the code exports."""

from datetime import timedelta
from pathlib import Path

import pytest
from sqlalchemy import update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.metrics import REGISTRY
from app.modules.search import index_metrics
from app.modules.search.chunk_models import IndexJob
from app.modules.search.gauges import index_gauges, update_index_gauges
from app.worker.due import DueLoop
from scripts.check_alert_metrics import exported_names
from tests.factories_index import Indexing
from tests.factories_mail_loop import Beside
from tests.factories_wiki import Wiki, new_page
from tests.support.clock import SettableClock

RULES = (
    Path(__file__).resolve().parents[2] / "deploy/helm/to-herd-cats-ai/files/prometheus-rules.yaml"
)


def test_every_outcome_is_there_from_the_start() -> None:
    for outcome in index_metrics.OUTCOMES:
        assert REGISTRY.get_sample_value("herd_index_jobs_total", {"outcome": outcome}) is not None


def test_an_unknown_outcome_is_refused() -> None:
    with pytest.raises(ValueError):
        index_metrics.counted("urlaub.md")


def test_the_metrics_are_exported_and_the_alert_names_them() -> None:
    assert {"herd_index_jobs_total", "herd_index_backlog", "herd_index_lag_seconds"} <= (
        exported_names()
    )
    rules = RULES.read_text()
    assert "HerdIndexLagging" in rules
    assert "(herd_index_lag_seconds) > 1800" in rules


async def _waiting(wiki: Wiki, indexing: Indexing) -> None:
    """A first generation built, then two pages changed: two jobs wait."""
    first = await new_page(wiki.editor, wiki.space_id, "Eins", content_md="a")
    second = await new_page(wiki.editor, wiki.space_id, "Zwei", content_md="b")
    await indexing.run()
    for page in (first, second):
        r = await wiki.editor.patch(
            f"/api/pages/{page['id']}", json={"content_md": "neu", "version": page["version"]}
        )
        assert r.status_code == 200, r.text


async def test_the_gauges_read_backlog_and_lag(
    wiki: Wiki, indexing: Indexing, session: AsyncSession
) -> None:
    await _waiting(wiki, indexing)
    now = indexing.clock.now()
    await session.execute(update(IndexJob).values(due_at=now - timedelta(minutes=31)))
    await update_index_gauges(session, now)
    gauges = index_gauges()
    assert gauges.backlog._value.get() == 2
    assert gauges.lag._value.get() == pytest.approx(31 * 60)
    # Jobs a loop holds now hold no lag; they still wait.
    await session.execute(update(IndexJob).values(leased_until=now + timedelta(minutes=1)))
    await update_index_gauges(session, now)
    assert gauges.lag._value.get() == 0
    assert gauges.backlog._value.get() == 2


async def test_in_maintenance_the_lag_reads_zero(
    wiki: Wiki, indexing: Indexing, session: AsyncSession
) -> None:
    await _waiting(wiki, indexing)
    now = indexing.clock.now()
    loop = DueLoop(Beside(session), clock=SettableClock(now), paused=lambda: False)  # type: ignore[arg-type]
    await loop.update_metrics()
    assert index_gauges().lag._value.get() > 0
    loop.paused = lambda: True
    await loop.update_metrics()
    assert index_gauges().lag._value.get() == 0
