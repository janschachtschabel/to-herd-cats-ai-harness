"""The evaluation of the calendar's measurements (plan M10 Tasks 3c and 23): p50, p95,
queries and work per call, and the verdict against the gate, from a fixed series per
subcommand (`window`, `freebusy`; the others in test_measure_calendar_checks.py). The
code is scripts/measure_calendar_report.py; it needs neither a database nor a server."""

import json
from pathlib import Path
from typing import Any

import pytest

from scripts import measure_calendar_report as report


def _calls(millis: range | list[int], **fields: int) -> list[report.Call]:
    return [
        report.Call(ms=float(ms), queries=fields.get("queries", 3), **_extra(fields))
        for ms in millis
    ]


def _extra(fields: dict[str, int]) -> dict[str, int]:
    return {k: v for k, v in fields.items() if k != "queries"}


def test_percentile_is_the_nearest_rank() -> None:
    values = [float(v) for v in range(200, 0, -1)]  # 200 … 1, unsorted on purpose
    assert report.percentile(values, 0.50) == 100
    assert report.percentile(values, 0.95) == 190
    assert report.percentile([7.0], 0.95) == 7
    assert report.percentile([1.0, 2.0, 3.0], 0.5) == 2
    with pytest.raises(ValueError):
        report.percentile([], 0.95)


def test_summary_gives_percentiles_queries_and_work_per_call() -> None:
    calls = _calls(range(1, 201), queries=4, work=1000, candidates=200, rows=20, occurrences=50)
    calls[0] = report.Call(ms=1.0, queries=6, work=3000, candidates=400, rows=65, occurrences=50)
    summary = report.summarise("week", calls)
    assert (summary.n, summary.p50_ms, summary.p95_ms, summary.max_ms) == (200, 100, 190, 200)
    assert summary.queries_max == 6
    assert summary.queries_mean == pytest.approx(4.01)
    assert summary.work_mean == pytest.approx(1010)
    assert summary.candidates_mean == pytest.approx(201)
    assert summary.rows_mean == pytest.approx(20.225)
    assert summary.occurrences_mean == 50
    assert summary.errors == 0


def test_summary_without_work_leaves_it_out() -> None:
    summary = report.summarise("week_route", _calls([10, 20, 30]))
    assert summary.work_mean is None and summary.candidates_mean is None
    assert summary.rows_mean is None and summary.occurrences_mean is None


def test_summary_counts_answers_that_are_not_200() -> None:
    calls = [*_calls([10, 20]), report.Call(ms=5.0, queries=2, status=422)]
    assert report.summarise("dense", calls).errors == 1


def test_the_gate_holds_below_300_ms_at_p95() -> None:
    runs = {
        "week": _calls(range(100, 300)),  # p95 289
        "availability_14": _calls(range(50, 250)),  # p95 239
        "week_all_pages": _calls(range(150, 350)),  # p95 339
        "week_mine": _calls(range(20, 220)),  # p95 209
        "month": _calls(range(500, 700)),  # not gated
    }
    verdicts = report.verdicts({case: report.summarise(case, c) for case, c in runs.items()})
    assert [(v.case, v.p95_ms, v.target_ms, v.met) for v in verdicts] == [
        ("week", 289, 300, True),
        ("availability_14", 239, 300, True),
        ("week_all_pages", 339, 300, False),
        ("week_mine", 209, 300, True),
    ]
    assert not report.passed(verdicts)  # the whole week (every page) is a target too
    assert report.passed(verdicts[:2])


def test_the_gate_fails_at_300_ms_a_missing_case_or_an_error() -> None:
    at_target = {"week": report.summarise("week", _calls([300] * 200))}
    verdicts = report.verdicts(at_target)
    assert [(v.case, v.met) for v in verdicts] == [
        ("week", False),
        ("availability_14", False),
        ("week_all_pages", False),
        ("week_mine", False),
    ]
    assert verdicts[1].p95_ms is None  # never measured
    assert not report.passed(verdicts)

    erring = [*_calls([10] * 199), report.Call(ms=10.0, queries=2, status=422)]
    summaries = {
        "week": report.summarise("week", erring),
        "availability_14": report.summarise("availability_14", _calls([10] * 200)),
        "week_all_pages": report.summarise("week_all_pages", _calls([40] * 200)),
        "week_mine": report.summarise("week_mine", _calls([12] * 200)),
    }
    assert [v.met for v in report.verdicts(summaries)] == [False, True, True, True]


def test_the_gate_needs_200_calls_per_case() -> None:
    """The plan's gate is read over more than 200 calls (review M10 task 3c, R3c-3): a
    case with fewer is not met however fast, and the verdict names `n`."""
    summaries = {
        "week": report.summarise("week", _calls([10] * 199)),
        "availability_14": report.summarise("availability_14", _calls([10] * 200)),
        "week_all_pages": report.summarise("week_all_pages", _calls([10] * 5)),
        "week_mine": report.summarise("week_mine", _calls([10] * 200)),
    }
    verdicts = report.verdicts(summaries)
    assert [(v.case, v.n, v.met) for v in verdicts] == [
        ("week", 199, False),
        ("availability_14", 200, True),
        ("week_all_pages", 5, False),
        ("week_mine", 200, True),
    ]
    text, ok = report.render([report.Run(cases={c: _calls([10] * 5) for c in summaries})])
    assert not ok
    assert "Gate run 1 week: n 5 < 200, p95 10.0 < 300 ms FAILED" in text


def test_several_runs_are_judged_each_and_their_spread_shown(tmp_path: Path) -> None:
    def run(path: Path, week_ms: int, load: float) -> Path:
        cases = {
            "week": [{"ms": week_ms, "queries": 3, "work": 900} for _ in range(200)],
            "availability_14": [{"ms": 20, "queries": 2} for _ in range(200)],
            "week_all_pages": [{"ms": 90, "queries": 8} for _ in range(200)],
            "week_mine": [{"ms": 30, "queries": 2} for _ in range(200)],
        }
        path.write_text(json.dumps({"context": {"load_average": load}, "cases": cases}))
        return path

    first, second = run(tmp_path / "a.json", 120, 2.5), run(tmp_path / "b.json", 310, 9.0)
    loaded = [report.load(first), report.load(second)]
    assert loaded[0].context == {"load_average": 2.5}
    assert loaded[0].cases["week"][0] == report.Call(ms=120.0, queries=3, work=900)

    text, ok = report.render(loaded)
    assert not ok  # the second run misses the week's gate
    assert "| week | 1 | 200 | 120.0 | 120.0 |" in text
    assert "| week | 2 | 200 | 310.0 | 310.0 |" in text
    assert "week: p95 120.0–310.0 ms over 2 runs" in text
    assert "load_average 2.5" in text and "load_average 9.0" in text
    assert "FAILED" in text

    assert report.main([str(first)]) == 0
    assert report.main([str(first), str(second)]) == 1


def _write(path: Path, data: dict[str, Any]) -> Path:
    path.write_text(json.dumps(data))
    return path


def _call_dicts(millis: list[int] | range, status: int = 200) -> list[dict[str, Any]]:
    return [{"ms": ms, "queries": 7, "status": status} for ms in millis]


def test_a_run_without_a_command_is_a_window_run(tmp_path: Path) -> None:
    """Task 3c's files name no command: they are window runs, judged as before."""
    assert report.load(_write(tmp_path / "old.json", {"cases": {}})).command == "window"
    run = {"command": "freebusy", "context": {}, "cases": {}}
    assert report.load(_write(tmp_path / "fb.json", run)).command == "freebusy"


def test_free_busy_is_judged_per_case_against_300_ms(tmp_path: Path) -> None:
    """Free/busy over the real route for 3 and for 20 people over 14 days (Task 23):
    each case at p95 under 300 ms over at least 200 calls, every call answered."""
    cases = {
        "freebusy_3_14": _call_dicts(range(20, 220)),  # p95 209
        "freebusy_20_14": _call_dicts(range(110, 310)),  # p95 299
    }
    run = report.load(_write(tmp_path / "a.json", {"command": "freebusy", "cases": cases}))
    text, ok = report.render([run])
    assert ok, text
    assert "| freebusy_20_14 | 1 | 200 | 209.0 | 299.0 | 309.0 | 7.0/7 |" in text
    assert "Gate run 1 freebusy_3_14: n 200 >= 200, p95 209.0 < 300 ms met" in text
    assert "Gate run 1 freebusy_20_14: n 200 >= 200, p95 299.0 < 300 ms met" in text
    assert "Gate run 1 week" not in text  # a free/busy run is judged by its own gate

    cases["freebusy_20_14"] = _call_dicts([100] * 199) + _call_dicts([5], status=429)
    run = report.load(_write(tmp_path / "b.json", {"command": "freebusy", "cases": cases}))
    text, ok = report.render([run])
    assert not ok  # a refused call (the query limit) fails the case
    assert "Gate run 1 freebusy_20_14: n 200 >= 200, p95 100.0 < 300 ms FAILED" in text
