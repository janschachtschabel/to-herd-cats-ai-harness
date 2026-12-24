"""The conversion's metrics (plan M5 rest, decision 11, task 3): the counter by outcome,
every outcome there from the start, labels fixed words only (U1); the two gauges read
by the due loop (0 lag in maintenance); and every alert names metrics the code
exports."""

from datetime import timedelta
from pathlib import Path

import pytest
from sqlalchemy import update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.metrics import REGISTRY
from app.core.models_base import utcnow
from app.modules.wiki import conversion_metrics
from app.modules.wiki.conversion_gauges import conversion_gauges, update_conversion_gauges
from app.modules.wiki.conversion_models import AttachmentConversion
from app.worker.conversion import AT_ONCE
from app.worker.due import DueLoop
from scripts.check_alert_metrics import exported_names
from tests.factories_conversion import uploaded
from tests.factories_mail_loop import Beside
from tests.factories_wiki import Wiki, new_page
from tests.support.clock import SettableClock

RULES = (
    Path(__file__).resolve().parents[2] / "deploy/helm/to-herd-cats-ai/files/prometheus-rules.yaml"
)


def _value(name: str, **labels: str) -> float:
    return REGISTRY.get_sample_value(name, labels) or 0.0


def test_every_outcome_is_there_from_the_start() -> None:
    for outcome in conversion_metrics.OUTCOMES:
        assert REGISTRY.get_sample_value("herd_conversions_total", {"outcome": outcome}) is not None


def test_an_unknown_outcome_is_refused() -> None:
    with pytest.raises(ValueError):
        conversion_metrics.converted("bericht.csv")


def test_the_metrics_are_exported_and_the_alert_names_them() -> None:
    names = exported_names()
    assert {
        "herd_conversions_total",
        "herd_conversion_backlog",
        "herd_conversion_lag_seconds",
    } <= names
    rules = RULES.read_text()
    assert "HerdConversionLagging" in rules
    assert "(herd_conversion_lag_seconds) > 900" in rules


def test_the_alert_names_the_loops_own_width() -> None:
    """Module review M5 MA5-2: the operator reckons throughput from the sentence."""
    rules = RULES.read_text()
    word = "file" if AT_ONCE == 1 else "files"
    assert f"({AT_ONCE} {word} at once per worker" in rules


async def test_the_gauges_read_backlog_and_lag(wiki: Wiki, session: AsyncSession) -> None:
    page = await new_page(wiki.editor, wiki.space_id, "Gauges")
    await uploaded(wiki.editor, page, "a.txt", b"x,y\n1,2\n")
    await uploaded(wiki.editor, page, "b.csv", b"x,y\n1,2\n")
    await uploaded(wiki.editor, page, "c.png", b"\x89PNG\r\n\x1a\n" + b"\x00" * 64)
    now = utcnow() + timedelta(minutes=20)
    await session.execute(
        update(AttachmentConversion).values(next_attempt_at=now - timedelta(minutes=16))
    )
    await update_conversion_gauges(session, now)
    gauges = conversion_gauges()
    assert gauges.backlog._value.get() == 2  # the picture has no row
    assert gauges.lag._value.get() == pytest.approx(16 * 60)
    # A row being converted now holds no lag; one done holds none either.
    await session.execute(
        update(AttachmentConversion).values(leased_until=now + timedelta(minutes=1))
    )
    await update_conversion_gauges(session, now)
    assert gauges.lag._value.get() == 0
    assert _value("herd_conversion_backlog") == 2


async def test_in_maintenance_the_lag_reads_zero(wiki: Wiki, session: AsyncSession) -> None:
    page = await new_page(wiki.editor, wiki.space_id, "Wartung")
    await uploaded(wiki.editor, page, "a.txt", b"Hallo\n")
    now = utcnow() + timedelta(hours=1)
    loop = DueLoop(Beside(session), clock=SettableClock(now), paused=lambda: False)  # type: ignore[arg-type]
    await loop.update_metrics()
    assert conversion_gauges().lag._value.get() > 0
    loop.paused = lambda: True
    await loop.update_metrics()
    assert conversion_gauges().lag._value.get() == 0
