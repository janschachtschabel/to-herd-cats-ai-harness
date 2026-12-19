"""Review of M10 task 21 (operation): proofs that fail until fixed."""

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.metrics import REGISTRY
from app.core.models_base import utcnow
from app.modules.calendars import metrics
from app.modules.calendars.ical import problems
from app.modules.calendars.importing import IMPORT_CODES
from app.worker import due
from tests.real_db import RealDb
from tests.support.clock import SettableClock


async def test_failing_calendar_gauges_do_not_freeze_the_automation_gauges(
    real_db: RealDb, monkeypatch: pytest.MonkeyPatch
) -> None:
    """R21-2: the calendar's gauges are read inside the automations' read, before the
    automation gauges are set: a calendar query that fails leaves
    `herd_automations_*` (HerdAutomationsLagging) at their last value."""

    async def broken(session: AsyncSession, now: object) -> None:
        raise RuntimeError("calendar gauge query failed")

    loop = due.DueLoop(real_db.database, clock=SettableClock(utcnow()))
    loop.metrics.due.set(41)  # a stale value from an earlier read
    monkeypatch.setattr(due, "update_calendar_gauges", broken)
    try:
        await loop.update_metrics()
    except RuntimeError:
        pass  # logged by the metrics loop; the automation gauges must be fresh anyway
    assert loop.metrics.due._value.get() != 41  # noqa: SLF001


async def test_import_skip_labels_are_the_known_codes_only(session: AsyncSession) -> None:
    """R21-4: the label is bounded by its form, not by the set of codes: a code the
    reader's child process made up (its JSON is taken as it comes,
    `ical/transport.py`) becomes a label of its own."""
    from app.core.db import run_after_commit  # noqa: PLC0415

    known = problems.CODES | IMPORT_CODES
    made_up = "ical.made_up_by_a_hostile_child"
    assert made_up not in known
    metrics.count_skipped(session, {made_up: 1})
    await run_after_commit(session)
    name = "herd_calendar_import_skipped_total"
    assert REGISTRY.get_sample_value(name, {"code": made_up}) is None


@pytest.mark.parametrize(
    ("document", "heading"),
    [("CALENDAR.md", "Operation"), ("de/KALENDER.md", "Betrieb")],
    ids=["en", "de"],
)
def test_the_operation_section_is_where_the_links_to_it_lead(document: str, heading: str) -> None:
    """R21-3: KALENDER.md held two headings „Betrieb“ (the mirror copies' and the new
    section). A renderer gives the first one the anchor `#betrieb`, so every link to
    `KALENDER.md#betrieb` (README, HOSTINGER, STECKBRIEF, AGENTEN, RELEASE-NEXT) opened
    the mirror copies' paragraph, not the operation section. The same holds for the
    English `CALENDAR.md#operation`."""
    from pathlib import Path  # noqa: PLC0415

    text = (Path(__file__).parents[2] / "docs" / document).read_text()
    headings = [line.lstrip("#").strip() for line in text.splitlines() if line.startswith("#")]
    assert headings.count(heading) == 1
