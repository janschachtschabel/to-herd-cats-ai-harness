"""The evaluation of the calendar's measurements that are not calls (plan M10 Task 23):
reminders, sync rounds and imports, their checks and how the report renders them, from
fixed series. The code is scripts/measure_calendar_checks.py (and the report's
dispatch); it needs neither a database nor a server."""

import json
from pathlib import Path
from typing import Any

import pytest

from scripts import measure_calendar_checks as checks
from scripts import measure_calendar_report as report


def _write(path: Path, data: dict[str, Any]) -> Path:
    path.write_text(json.dumps(data))
    return path


def _reminders(**changes: Any) -> dict[str, Any]:
    data: dict[str, Any] = {
        "due": 1000,
        "notifications": 1000,
        "reminders_fired": 1000,
        "workers": [
            {"sent": 340, "rss_start_kib": 180_000, "rss_max_kib": 190_000},
            {"sent": 330, "rss_start_kib": 181_000, "rss_max_kib": 195_000},
            {"sent": 330, "rss_start_kib": 179_000, "rss_max_kib": 188_000},
        ],
        "delays_s": [0.5 + i * 0.01 for i in range(1000)],  # 0.5 … 10.49
        "ready_before_due_s": 4.75,
    }
    return {**data, **changes}


def test_reminders_fire_exactly_once_and_their_duration_is_the_last_delay() -> None:
    summary = checks.reminder_summary(_reminders())
    assert (summary.due, summary.notifications, summary.fired) == (1000, 1000, 1000)
    assert summary.per_worker == [340, 330, 330]
    assert summary.first_s == pytest.approx(0.5)
    assert summary.p50_s == pytest.approx(5.49)  # nearest rank 500 of 1,000
    assert summary.p95_s == pytest.approx(9.99)
    assert summary.last_s == pytest.approx(10.49)
    assert summary.rss_max_mib == pytest.approx(195_000 / 1024)
    assert summary.ready_before_due_s == pytest.approx(4.75)
    assert [(c.name, c.met) for c in checks.reminder_checks(summary)] == [("exactly_once", True)]


def test_reminders_that_fired_nothing_have_no_delays_and_fail() -> None:
    """Workers that never fired leave no delay: the summary has none, the check fails
    (review R23-7), and the table says so instead of the report raising."""
    summary = checks.reminder_summary(_reminders(notifications=0, reminders_fired=0, delays_s=[]))
    assert (summary.first_s, summary.p50_s, summary.p95_s, summary.last_s) == (None,) * 4
    assert [c.met for c in checks.reminder_checks(summary)] == [False]
    rows, _ = checks.render_reminders(1, _reminders(delays_s=[]))
    assert "| – | – | – | – |" in rows[-1]


def test_a_reminder_run_started_late_says_so() -> None:
    """The due time is set once every worker is ready (review R23-6): the run file says
    how long before it they were; without (an older file) the table says „–“."""
    rows, _ = checks.render_reminders(1, _reminders())
    assert rows[-1].endswith("| 4.8 |")
    older = _reminders()
    del older["ready_before_due_s"]
    assert checks.reminder_summary(older).ready_before_due_s is None
    assert checks.render_reminders(1, older)[0][-1].endswith("| – |")


@pytest.mark.parametrize(
    "changes",
    [
        {"notifications": 1001},  # one occurrence told twice
        {"reminders_fired": 999},  # one left due
        {"workers": [{"sent": 340}, {"sent": 330}, {"sent": 331}]},  # counted twice
        {"delays_s": [1.0] * 999},
    ],
    ids=["twice", "left", "counted", "unseen"],
)
def test_reminders_fail_unless_each_fires_once(changes: dict[str, Any]) -> None:
    summary = checks.reminder_summary(_reminders(**changes))
    assert [c.met for c in checks.reminder_checks(summary)] == [False]


def _sync_round(**changes: Any) -> dict[str, Any]:
    data: dict[str, Any] = {
        "name": "first",
        "accounts": 200,
        "synced": 200,
        "failed": 0,
        "seconds": 41.5,
        "waited_s": 9.25,
        "events": 10_000,
        "connections": [1, 3, 6, 7, 6, 2],
        "rss_start_kib": 200_000,
        "rss_max_kib": 262_144,
        "children_max_kib": 40_960,
    }
    return {**data, **changes}


def test_a_sync_round_is_met_when_every_account_synced_once() -> None:
    summary = checks.sync_summary(_sync_round())
    assert (summary.name, summary.accounts, summary.synced, summary.failed) == (
        "first",
        200,
        200,
        0,
    )
    assert summary.seconds == 41.5
    assert summary.per_account_ms == pytest.approx(207.5)
    assert (summary.connections_max, summary.events) == (7, 10_000)
    assert (summary.rss_start_mib, summary.rss_max_mib) == (pytest.approx(195.3125), 256)
    assert (summary.waited_s, summary.children_max_mib) == (9.25, 40)
    assert [(c.name, c.met) for c in checks.sync_checks(summary)] == [("first_all_synced", True)]

    for changes in ({"synced": 199}, {"failed": 1, "synced": 199}, {"failed": 1}):
        summary = checks.sync_summary(_sync_round(**changes))
        assert [c.met for c in checks.sync_checks(summary)] == [False]


def _imported(**changes: Any) -> dict[str, Any]:
    data: dict[str, Any] = {
        "name": "new",
        "events": 5000,
        "status": 200,
        "created": 5000,
        "updated": 0,
        "unchanged": 0,
        "skipped": 0,
        "seconds": 12.25,
        "api_rss_before_kib": 300_000,
        "api_rss_max_kib": 409_600,
        "child_maxrss_kib": 153_600,
    }
    return {**data, **changes}


def test_an_import_is_met_when_every_event_came_in_and_its_peak_is_shown() -> None:
    summary = checks.import_summary(_imported())
    assert (summary.name, summary.events, summary.seconds) == ("new", 5000, 12.25)
    assert summary.per_event_ms == pytest.approx(2.45)
    assert (summary.api_growth_mib, summary.api_max_mib, summary.child_max_mib) == (
        pytest.approx(107.03125),
        400,
        150,
    )
    assert [(c.name, c.met) for c in checks.import_checks(summary)] == [("new_all_in", True)]
    again = checks.import_summary(_imported(name="again", created=0, unchanged=5000))
    assert [c.met for c in checks.import_checks(again)] == [True]  # its own file again
    changed = checks.import_summary(_imported(created=0, updated=4000, unchanged=1000))
    assert [c.met for c in checks.import_checks(changed)] == [True]

    for changes in ({"skipped": 1, "created": 4999}, {"status": 422}, {"created": 4990}):
        summary = checks.import_summary(_imported(**changes))
        assert [c.met for c in checks.import_checks(summary)] == [False]


def test_an_import_whose_child_was_not_seen_shows_no_peak() -> None:
    """The parse child's own peak is sampled while it runs (review R23-1); a child too
    short for a sample leaves 0, shown as „–“, never as a size."""
    assert checks.import_summary(_imported(child_maxrss_kib=0)).child_max_mib is None
    rows, _ = checks.render_imports(1, [_imported(child_maxrss_kib=0)])
    assert rows[-1].endswith("| 400.0 | – |")


def test_render_judges_each_run_by_its_command(tmp_path: Path) -> None:
    files = [
        _write(tmp_path / "r.json", {"command": "reminders", "reminders": _reminders()}),
        _write(tmp_path / "s.json", {"command": "sync", "rounds": [_sync_round()]}),
        _write(tmp_path / "i.json", {"command": "import", "imports": [_imported()]}),
    ]
    text, ok = report.render([report.load(f) for f in files])
    assert ok, text
    assert (
        "| 1 | 1000 | 1000 | 1000 | 340/330/330 | 0.50 | 5.49 | 9.99 | 10.49 | 190.4 | 4.8 |"
        in text
    )
    assert (
        "| first | 2 | 200 | 200 | 0 | 9.2 | 41.5 | 207.5 | 7 | 195.3 | 256.0 | 40.0 | 10000 |"
        in text
    )
    assert (
        "| new | 3 | 5000 | 200 | 5000 | 0 | 0 | 0 | 12.2 | 2.45 | 107.0 | 400.0 | 150.0 |" in text
    )
    assert "Check run 1 exactly_once: met" in text
    assert "Check run 2 first_all_synced: met" in text
    assert "Check run 3 new_all_in: met" in text
    assert text.endswith("Verdict: gate met")

    bad = _write(tmp_path / "bad.json", {"command": "import", "imports": [_imported(status=500)]})
    files.append(bad)
    text, ok = report.render([report.load(f) for f in files])
    assert not ok
    assert "Check run 4 new_all_in: FAILED (status 500, 5000 of 5000 in, 0 skipped)" in text
    assert report.main([str(f) for f in files]) == 1
