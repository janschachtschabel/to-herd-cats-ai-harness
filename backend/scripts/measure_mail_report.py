"""The evaluation of the mail measurements (plan M11 Task 23, decision 2: „jede Ansicht
kostet einen Anbieteraufruf“): the targets, fixed here before any run, and the verdict.

    uv run python -m scripts.measure_mail_report RUN.json [RUN.json …]

Each file names its subcommand (`command`, scripts/measure_mail.py):
- `view`: 20 people at once list their inbox (50 entries) and read one mail of it,
  against an IMAP stub that answers each connection after `STUB_DELAY_MS`; p95 of each
  (`view_list`, `view_read`) at most the delay + 300 ms, every call answered 200, over
  at least 200 calls each;
- `memory`: 8 calls at once, 4 of them downloads of the largest attachment a mail of
  `HERD_MAIL_MAX_BYTES` (25 MiB) holds; the API process's resident set grows by at most
  150 MiB (`rss_growth_mib`) and no call fails (`failed_calls`);
- `child`: reading a 2 MiB mail in the reader's child; p95 at most 1,000 ms
  (`child_read`, over at least 50 reads) and its own peak at most 256 MiB
  (`child_peak_mib`; the plan names time and memory, these two targets are ours);
- `intake`, `intake_slow`: 100 team mailboxes with 5 new mails each, polled by one
  worker process; the longest wait of a due mailbox stays under two intervals
  (`lag_intervals`, strict) and every mail becomes its ticket (`tickets_missing` 0);
  `intake_slow` puts 8 of them on a server that answers each connection after 10 s
  (review M11b MB-7);
- `hanging`: 8 calls to servers that never answer next to 50 ordinary ones; the
  ordinary ones keep the view's target (`ordinary`, all 200, at least 50 calls).
Exit 0 when every target holds.

Pure functions: scripts/measure_mail.py records, this module judges, and
tests/test_measure_mail_report.py checks it against fixed series."""

import json
import sys
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from scripts.measure_calendar_stats import percentile

STUB_DELAY_MS = 200  # the stub's answer time per connection (one provider call)
VIEW_MS = STUB_DELAY_MS + 300.0

LATENCY_GATES: dict[str, dict[str, float]] = {
    "view": {"view_list": VIEW_MS, "view_read": VIEW_MS},
    "hanging": {"ordinary": VIEW_MS},
    "child": {"child_read": 1000.0},
}
MIN_CALLS = {"view": 200, "hanging": 50, "child": 50}


@dataclass(frozen=True)
class Limit:
    most: float
    strict: bool = False  # strict: under `most`; else at most `most`

    def holds(self, value: float) -> bool:
        return value < self.most if self.strict else value <= self.most


_INTAKE = {"lag_intervals": Limit(2.0, strict=True), "tickets_missing": Limit(0.0)}
LIMITS: dict[str, dict[str, Limit]] = {
    "memory": {"rss_growth_mib": Limit(150.0), "failed_calls": Limit(0.0)},
    "child": {"child_peak_mib": Limit(256.0)},
    "intake": _INTAKE,
    "intake_slow": _INTAKE,
}
COMMANDS = set(LATENCY_GATES) | set(LIMITS)


@dataclass(frozen=True)
class Call:
    ms: float
    status: int = 200


@dataclass(frozen=True)
class Summary:
    case: str
    n: int
    p50_ms: float
    p95_ms: float
    max_ms: float
    errors: int


@dataclass(frozen=True)
class Verdict:
    name: str
    value: float | None
    most: float
    met: bool
    detail: str


@dataclass(frozen=True)
class Run:
    command: str
    context: dict[str, Any] = field(default_factory=dict)
    cases: dict[str, list[Call]] = field(default_factory=dict)
    values: dict[str, float] = field(default_factory=dict)


def parse(data: Mapping[str, Any]) -> Run:
    cases = {
        name: [Call(float(c["ms"]), int(c.get("status", 200))) for c in calls]  # more is shown
        for name, calls in data.get("cases", {}).items()
    }
    values = {k: float(v) for k, v in data.get("values", {}).items()}
    return Run(str(data["command"]), dict(data.get("context", {})), cases, values)


def load(path: Path) -> Run:
    return parse(json.loads(path.read_text()))


def summarise(case: str, calls: Sequence[Call]) -> Summary:
    millis = [c.ms for c in calls]
    return Summary(
        case,
        len(calls),
        percentile(millis, 0.50),
        percentile(millis, 0.95),
        max(millis),
        sum(c.status != 200 for c in calls),
    )


def _latency(run: Run, case: str, target: float) -> Verdict:
    calls = run.cases.get(case)
    if not calls:
        return Verdict(case, None, target, False, "never measured")
    s, least = summarise(case, calls), MIN_CALLS[run.command]
    met = s.n >= least and s.errors == 0 and s.p95_ms <= target
    enough = ">=" if s.n >= least else "<"
    detail = f"n {s.n} {enough} {least}, {s.errors} not 200"
    return Verdict(case, s.p95_ms, target, met, detail)


def _value(run: Run, name: str, limit: Limit) -> Verdict:
    value = run.values.get(name)
    if value is None:
        return Verdict(name, None, limit.most, False, "never measured")
    return Verdict(name, value, limit.most, limit.holds(value), "")


def judge(run: Run) -> list[Verdict]:
    if run.command not in COMMANDS:
        raise ValueError(f"unknown command {run.command!r}")
    found = [_latency(run, c, t) for c, t in LATENCY_GATES.get(run.command, {}).items()]
    found += [_value(run, n, limit) for n, limit in LIMITS.get(run.command, {}).items()]
    return found


def _num(value: float | None) -> str:
    return "–" if value is None else f"{value:.1f}"


def _line(number: int, command: str, v: Verdict) -> str:
    state = "met" if v.met else "FAILED"
    if v.name in LATENCY_GATES.get(command, {}):
        return (
            f"Gate run {number} {command} {v.name}: {v.detail.split(',')[0]},"
            f" p95 {_num(v.value)} <= {v.most:.0f} ms {state}"
            + ("" if v.met or "never" in v.detail else f" ({v.detail})")
        )
    sign = "<" if LIMITS[command][v.name].strict else "<="
    return f"Gate run {number} {command} {v.name}: {_num(v.value)} {sign} {v.most:g} {state}"


def render(runs: Sequence[Run]) -> tuple[str, bool]:
    """A Markdown report of the runs and whether every target held."""
    lines = [
        "| case | run | n | p50 ms | p95 ms | max ms | not 200 |",
        "|---|---|---|---|---|---|---|",
    ]
    for number, run in enumerate(runs, start=1):
        for case, calls in run.cases.items():
            s = summarise(case, calls)
            lines.append(
                f"| {case} | {number} | {s.n} | {s.p50_ms:.1f} | {s.p95_ms:.1f}"
                f" | {s.max_ms:.1f} | {s.errors} |"
            )
    lines.append("")
    for number, run in enumerate(runs, start=1):
        context = ", ".join(f"{k} {v}" for k, v in sorted(run.context.items()))
        lines.append(f"Run {number} ({run.command}): {context}")
        for name, value in sorted(run.values.items()):
            lines.append(f"  {name}: {value:g}")
    lines.append("")
    ok = True
    for number, run in enumerate(runs, start=1):
        for v in judge(run):
            ok = ok and v.met
            lines.append(_line(number, run.command, v))
    lines.append(f"Verdict: {'targets met' if ok else 'targets FAILED'}")
    return "\n".join(lines), ok


def main(argv: Sequence[str]) -> int:
    text, ok = render([load(Path(arg)) for arg in argv])
    print(text)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
