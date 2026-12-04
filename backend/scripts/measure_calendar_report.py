"""The evaluation of the calendar's measurements (plan M10 Task 3c, the gate for Tasks 4
to 9, and Task 23, the measurement for the Steckbrief): per case p50, p95 and max of the
calls, queries per call, and the expansion's counted work, candidates, rows and
occurrences per call; the verdict against the gate.

    uv run python -m scripts.measure_calendar_report RUN.json [RUN.json …]

Each file names its subcommand (`command`; Task 3c's files name none: `window`):
- `window`: the week view (`week`), „Meine Termine“'s week (`week_mine`, Task 23) and
  the availability load over 14 days (`availability_14`) at p95 under 300 ms per call,
  and the whole week with every page (`week_all_pages`) too;
- `freebusy`: free/busy over the real route for 3 and for 20 people over 14 days
  (`freebusy_3_14`, `freebusy_20_14`) at p95 under 300 ms, the target of Task 3c's
  availability load;
each case every call answered (status 200), over at least 200 calls (`MIN_CALLS`; the
plan reads the gate "über 200 Aufrufe"). `reminders`, `sync` and `import` are judged by
their checks (`measure_calendar_checks.py`: each reminder exactly once, every account
synced, every event imported). Several runs (repeated because other work shares the
machine) are judged each, and the spread of each case's p95 is shown. Exit 0 when every
gate and check holds.

Pure functions; scripts/measure_calendar.py records, this module judges, and
tests/test_measure_calendar_report.py checks it against fixed series.
"""

import json
import sys
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from scripts import measure_calendar_checks as checks
from scripts.measure_calendar_stats import percentile

__all__ = ["GATES_MS", "MIN_CALLS", "Call", "Run", "percentile", "render", "verdicts"]

# The plan's gate (week view and availability over 14 days, per call), the whole week
# with every page as one more target (the coordinator's, after remedies a and b), and
# „Meine Termine“'s week (Task 23: the week view with attendees).
GATES_MS = {
    "week": 300.0,
    "availability_14": 300.0,
    "week_all_pages": 300.0,
    "week_mine": 300.0,
}
# Free/busy over the real route (Task 23), at Task 3c's target for the availability load.
FREEBUSY_GATES_MS = {"freebusy_3_14": 300.0, "freebusy_20_14": 300.0}
GATES_OF = {"window": GATES_MS, "freebusy": FREEBUSY_GATES_MS}
MIN_CALLS = 200


@dataclass(frozen=True)
class Call:
    """One call: its duration, the SQL statements it sent, its answer, and what the
    expansion counted (None where the path cannot see it, e.g. through the route)."""

    ms: float
    queries: int
    status: int = 200
    work: int | None = None
    candidates: int | None = None
    rows: int | None = None
    occurrences: int | None = None


@dataclass(frozen=True)
class Summary:
    case: str
    n: int
    p50_ms: float
    p95_ms: float
    max_ms: float
    queries_mean: float
    queries_max: int
    errors: int
    work_mean: float | None
    candidates_mean: float | None
    rows_mean: float | None
    occurrences_mean: float | None


@dataclass(frozen=True)
class Verdict:
    case: str
    p95_ms: float | None  # None: never measured
    target_ms: float
    met: bool
    n: int = 0  # the calls it was read over


@dataclass(frozen=True)
class Run:
    context: dict[str, Any] = field(default_factory=dict)
    cases: dict[str, list[Call]] = field(default_factory=dict)
    command: str = "window"
    data: dict[str, Any] = field(default_factory=dict)  # the whole file


def _mean(values: Sequence[int | None]) -> float | None:
    known = [v for v in values if v is not None]
    return sum(known) / len(known) if known else None


def summarise(case: str, calls: Sequence[Call]) -> Summary:
    millis = [c.ms for c in calls]
    queries = [c.queries for c in calls]
    return Summary(
        case=case,
        n=len(calls),
        p50_ms=percentile(millis, 0.50),
        p95_ms=percentile(millis, 0.95),
        max_ms=max(millis),
        queries_mean=sum(queries) / len(queries),
        queries_max=max(queries),
        errors=sum(c.status != 200 for c in calls),
        work_mean=_mean([c.work for c in calls]),
        candidates_mean=_mean([c.candidates for c in calls]),
        rows_mean=_mean([c.rows for c in calls]),
        occurrences_mean=_mean([c.occurrences for c in calls]),
    )


def verdicts(
    summaries: Mapping[str, Summary], gates: Mapping[str, float] = GATES_MS
) -> list[Verdict]:
    """One per gated case: met when measured over at least `MIN_CALLS` calls, every
    call answered, p95 under target."""
    found = []
    for case, target in gates.items():
        summary = summaries.get(case)
        if summary is None:
            found.append(Verdict(case, None, target, False))
            continue
        met = summary.n >= MIN_CALLS and summary.errors == 0 and summary.p95_ms < target
        found.append(Verdict(case, summary.p95_ms, target, met, summary.n))
    return found


def passed(found: Sequence[Verdict]) -> bool:
    return all(v.met for v in found)


def load(path: Path) -> Run:
    data = json.loads(path.read_text())
    cases = {
        case: [Call(**call) for call in calls] for case, calls in data.get("cases", {}).items()
    }
    command = str(data.get("command", "window"))
    return Run(context=dict(data.get("context", {})), cases=cases, command=command, data=data)


def _num(value: float | None) -> str:
    return "–" if value is None else f"{value:.1f}"


def _checked(number: int, run: Run) -> tuple[list[str], list[checks.Check]]:
    if run.command == "reminders":
        return checks.render_reminders(number, run.data["reminders"])
    if run.command == "sync":
        return checks.render_sync(number, run.data["rounds"])
    if run.command == "import":
        return checks.render_imports(number, run.data["imports"])
    raise ValueError(f"unknown command {run.command!r}")


def render(runs: Sequence[Run]) -> tuple[str, bool]:
    """A Markdown report of the runs and whether every run met its gate and checks."""
    lines = [
        "| case | run | n | p50 ms | p95 ms | max ms | queries Ø/max | work Ø | candidates Ø"
        " | rows Ø | occurrences Ø | not 200 |",
        "|---|---|---|---|---|---|---|---|---|---|---|---|",
    ]
    p95s: dict[str, list[float]] = {}
    judged: list[tuple[int, Verdict]] = []
    tables: list[str] = []
    found: list[tuple[int, checks.Check]] = []
    for number, run in enumerate(runs, start=1):
        if run.command not in GATES_OF:
            rows, run_checks = _checked(number, run)
            tables += ["", *rows]
            found += [(number, c) for c in run_checks]
            continue
        summaries = {case: summarise(case, calls) for case, calls in run.cases.items()}
        for s in summaries.values():
            p95s.setdefault(s.case, []).append(s.p95_ms)
            lines.append(
                f"| {s.case} | {number} | {s.n} | {s.p50_ms:.1f} | {s.p95_ms:.1f}"
                f" | {s.max_ms:.1f} | {s.queries_mean:.1f}/{s.queries_max}"
                f" | {_num(s.work_mean)} | {_num(s.candidates_mean)} | {_num(s.rows_mean)}"
                f" | {_num(s.occurrences_mean)} | {s.errors} |"
            )
        judged += [(number, v) for v in verdicts(summaries, GATES_OF[run.command])]
    if not any(run.command in GATES_OF for run in runs):
        lines = []  # no calls: no table of them
    lines += tables
    lines.append("")
    for number, run in enumerate(runs, start=1):
        context = ", ".join(f"{k} {v}" for k, v in sorted(run.context.items()))
        lines.append(f"Run {number} ({run.command}): {context}")
    lines.append("")
    for case, values in p95s.items():
        lines.append(f"{case}: p95 {min(values):.1f}–{max(values):.1f} ms over {len(values)} runs")
    lines.append("")
    for number, v in judged:
        state = "met" if v.met else "FAILED"
        enough = ">=" if v.n >= MIN_CALLS else "<"
        lines.append(
            f"Gate run {number} {v.case}: n {v.n} {enough} {MIN_CALLS},"
            f" p95 {_num(v.p95_ms)} < {v.target_ms:.0f} ms {state}"
        )
    for number, c in found:
        lines.append(f"Check run {number} {c.name}: {'met' if c.met else 'FAILED'} ({c.detail})")
    ok = all(v.met for _, v in judged) and all(c.met for _, c in found)
    lines.append(f"Verdict: {'gate met' if ok else 'gate FAILED'}")
    return "\n".join(lines), ok


def main(argv: Sequence[str]) -> int:
    text, ok = render([load(Path(arg)) for arg in argv])
    print(text)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
