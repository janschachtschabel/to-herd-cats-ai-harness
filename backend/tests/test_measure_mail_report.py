"""The evaluation of the mail measurements (plan M11 Task 23): the targets fixed before
any run, p50/p95 of the calls, the value limits (memory, lag, tickets) and the verdict,
from fixed series. The code is scripts/measure_mail_report.py; it needs neither a
database nor a server."""

import json
from pathlib import Path
from typing import Any

import pytest

from scripts import measure_mail_report as report


def _calls(millis: range | list[int], status: int = 200) -> list[dict[str, Any]]:
    return [{"ms": float(ms), "status": status} for ms in millis]


def _run(command: str, **parts: Any) -> report.Run:
    return report.parse({"command": command, "context": {"cpus": 4}, **parts})


def test_the_targets_are_the_plans_and_fixed_before_any_run() -> None:
    delay = report.STUB_DELAY_MS
    assert delay == 200
    assert report.LATENCY_GATES["view"] == {"view_list": delay + 300, "view_read": delay + 300}
    assert report.LATENCY_GATES["hanging"] == {"ordinary": delay + 300}
    assert report.LIMITS["memory"]["rss_growth_mib"] == report.Limit(150.0, strict=False)
    assert report.LIMITS["intake"]["lag_intervals"] == report.Limit(2.0, strict=True)
    assert report.LIMITS["intake_slow"]["lag_intervals"] == report.Limit(2.0, strict=True)
    assert report.MIN_CALLS["view"] == 200
    assert report.MIN_CALLS["hanging"] == 50


def test_percentiles_of_a_case() -> None:
    summary = report.summarise("view_list", [report.Call(float(v)) for v in range(200, 0, -1)])
    assert (summary.n, summary.p50_ms, summary.p95_ms, summary.max_ms) == (200, 100, 190, 200)
    assert summary.errors == 0


def test_a_view_run_meets_its_gate_at_the_target_inclusive() -> None:
    run = _run(
        "view",
        cases={"view_list": _calls([500] * 200), "view_read": _calls(range(301, 501))},
    )
    found = report.judge(run)
    assert [(v.name, v.met) for v in found] == [("view_list", True), ("view_read", True)]
    assert (found[0].value, found[1].value) == (500, 490)  # nearest rank: the 190th


def test_a_view_run_fails_on_a_slow_p95_a_refusal_or_too_few_calls() -> None:
    slow = _run("view", cases={"view_list": _calls([501] * 200), "view_read": _calls([10] * 200)})
    assert [v.met for v in report.judge(slow)] == [False, True]
    refused = _calls([10] * 199) + _calls([3], status=429)
    busy = _run("view", cases={"view_list": refused, "view_read": _calls([10] * 200)})
    first = report.judge(busy)[0]
    assert not first.met and "1 not 200" in first.detail
    few = _run("view", cases={"view_list": _calls([10] * 199), "view_read": _calls([10] * 200)})
    assert not report.judge(few)[0].met
    missing = _run("view", cases={"view_read": _calls([10] * 200)})
    assert [(v.name, v.met) for v in report.judge(missing)][0] == ("view_list", False)


def test_value_limits_inclusive_and_strict() -> None:
    at = _run("memory", values={"rss_growth_mib": 150.0, "failed_calls": 0})
    assert all(v.met for v in report.judge(at))
    over = _run("memory", values={"rss_growth_mib": 150.1, "failed_calls": 0})
    assert [v.met for v in report.judge(over)] == [False, True]
    intake = _run("intake", values={"lag_intervals": 2.0, "tickets_missing": 0})
    assert [v.met for v in report.judge(intake)] == [False, True]  # under two: strict
    fine = _run("intake", values={"lag_intervals": 1.2, "tickets_missing": 0})
    assert all(v.met for v in report.judge(fine))
    lost = _run("intake", values={"lag_intervals": 1.2, "tickets_missing": 3})
    assert not all(v.met for v in report.judge(lost))
    unknown = _run("memory", values={"failed_calls": 0})
    assert not report.judge(unknown)[0].met  # a value never measured fails


def test_the_child_is_judged_by_time_and_memory() -> None:
    run = _run(
        "child",
        cases={"child_read": _calls([400] * 50)},
        values={"child_peak_mib": 120.0},
    )
    assert all(v.met for v in report.judge(run))
    heavy = _run(
        "child", cases={"child_read": _calls([400] * 50)}, values={"child_peak_mib": 300.0}
    )
    assert [v.met for v in report.judge(heavy)] == [True, False]


def test_an_unknown_command_is_refused() -> None:
    with pytest.raises(ValueError, match="unknown command"):
        report.judge(_run("nothing"))


def test_render_states_each_verdict_and_the_whole(tmp_path: Path) -> None:
    good = {
        "command": "hanging",
        "context": {"cpus": 4, "head": "abc1234"},
        "cases": {"ordinary": [{"ms": 50.0, "status": 200}] * 50, "hanging": _calls([30_000] * 8)},
        "values": {},
    }
    bad = {
        "command": "memory",
        "context": {"cpus": 4},
        "cases": {},
        "values": {"rss_growth_mib": 400.0, "failed_calls": 0},
    }
    paths = []
    for n, data in enumerate((good, bad)):
        path = tmp_path / f"run{n}.json"
        path.write_text(json.dumps(data))
        paths.append(path)
    text, ok = report.render([report.load(p) for p in paths])
    assert not ok
    assert "| hanging | 1 | 8 |" in text  # every case is shown, gated or not
    assert "Gate run 1 hanging ordinary: n 50 >= 50, p95 50.0 <= 500 ms met" in text
    assert "Gate run 2 memory rss_growth_mib: 400.0 <= 150 FAILED" in text
    assert "Run 1 (hanging): cpus 4, head abc1234" in text
    assert text.endswith("Verdict: targets FAILED")
    alone, ok_alone = report.render([report.load(paths[0])])
    assert ok_alone and alone.endswith("Verdict: targets met")
    assert report.main([str(paths[0])]) == 0
    assert report.main([str(p) for p in paths]) == 1
