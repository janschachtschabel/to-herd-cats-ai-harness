"""The evaluation of the calendar's measurements that are not calls (plan M10 Task 23):
1,000 reminders due at once with three worker processes (`reminders`), sync rounds of
200 linked accounts against the CalDAV stub (`sync`) and importing a `.ics` of 5,000
events (`import`). Each gives a summary and its checks: each reminder fired exactly
once, every account synced in each round, every event imported. Durations, database
connections and memory are shown, not judged (the plan names no target for them). A
value the run could not see (no delay, a child too short for a sample, an older file
without the field) is None and shown as „–“.

Pure functions; scripts/measure_calendar.py records, measure_calendar_report.py renders,
tests/test_measure_calendar_report.py checks them against fixed series.
"""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from scripts.measure_calendar_stats import percentile

KIB_PER_MIB = 1024
NONE = "–"


def _shown(value: float | None, spec: str) -> str:
    return NONE if value is None else format(value, spec)


def _mib(kib: Any) -> float | None:
    """KiB as MiB; 0 or absent (not seen) is None."""
    return int(kib) / KIB_PER_MIB if kib else None


@dataclass(frozen=True)
class Check:
    name: str
    met: bool
    detail: str = ""


@dataclass(frozen=True)
class ReminderSummary:
    due: int
    notifications: int  # `event_reminder` notifications made
    fired: int  # reminders that moved past the occurrence (`reminded_for` set)
    per_worker: list[int]  # each worker's `herd_calendar_reminders_total{outcome="sent"}`
    delays: int  # notifications whose delay was read
    first_s: float | None  # after the due time; None: nothing fired
    p50_s: float | None
    p95_s: float | None
    last_s: float | None  # the duration: the last notification after the due time
    rss_max_mib: float  # the largest worker's
    ready_before_due_s: float | None  # every worker ready this long before the due time


def reminder_summary(data: Mapping[str, Any]) -> ReminderSummary:
    delays = [float(d) for d in data["delays_s"]]
    workers = list(data["workers"])
    return ReminderSummary(
        due=int(data["due"]),
        notifications=int(data["notifications"]),
        fired=int(data["reminders_fired"]),
        per_worker=[int(w["sent"]) for w in workers],
        delays=len(delays),
        first_s=min(delays) if delays else None,
        p50_s=percentile(delays, 0.50) if delays else None,
        p95_s=percentile(delays, 0.95) if delays else None,
        last_s=max(delays) if delays else None,
        rss_max_mib=max(int(w.get("rss_max_kib", 0)) for w in workers) / KIB_PER_MIB,
        ready_before_due_s=data.get("ready_before_due_s"),
    )


def reminder_checks(summary: ReminderSummary) -> list[Check]:
    """Exactly once: as many notifications, reminders fired, counted sends and read
    delays as reminders were due."""
    counts = (summary.notifications, summary.fired, sum(summary.per_worker), summary.delays)
    met = all(count == summary.due for count in counts)
    detail = (
        f"{summary.due} due, {summary.notifications} notifications, {summary.fired} fired,"
        f" {sum(summary.per_worker)} counted, {summary.delays} delays"
    )
    return [Check("exactly_once", met, detail)]


@dataclass(frozen=True)
class SyncSummary:
    name: str
    accounts: int
    synced: int
    failed: int
    waited_s: float | None  # from due to the first claim: the loop's idle poll, not work
    seconds: float  # from the first claim to the last account's round ended
    per_account_ms: float
    connections_max: int  # the worker's and the measuring process's (pg_stat_activity)
    rss_start_mib: float
    rss_max_mib: float  # the worker alone, without its parse children
    children_max_mib: float | None  # the largest parse child's own peak (VmHWM)
    events: int  # event rows in the linked calendars after the round


def sync_summary(data: Mapping[str, Any]) -> SyncSummary:
    accounts, seconds = int(data["accounts"]), float(data["seconds"])
    return SyncSummary(
        name=str(data["name"]),
        accounts=accounts,
        synced=int(data["synced"]),
        failed=int(data["failed"]),
        waited_s=data.get("waited_s"),
        seconds=seconds,
        per_account_ms=seconds * 1000 / accounts if accounts else 0.0,
        connections_max=max(data["connections"], default=0),
        rss_start_mib=int(data["rss_start_kib"]) / KIB_PER_MIB,
        rss_max_mib=int(data["rss_max_kib"]) / KIB_PER_MIB,
        children_max_mib=_mib(data.get("children_max_kib")),
        events=int(data["events"]),
    )


def sync_checks(summary: SyncSummary) -> list[Check]:
    met = summary.failed == 0 and summary.synced == summary.accounts
    detail = f"{summary.synced} of {summary.accounts} synced, {summary.failed} failed"
    return [Check(f"{summary.name}_all_synced", met, detail)]


@dataclass(frozen=True)
class ImportSummary:
    name: str
    events: int  # in the file
    status: int
    created: int
    updated: int
    unchanged: int  # named in the file as they are (its own file again)
    skipped: int
    seconds: float
    per_event_ms: float
    api_growth_mib: float  # the API process's resident set above where it began
    api_max_mib: float
    child_max_mib: float | None  # the parse child's own peak (VmHWM); None: not seen


def import_summary(data: Mapping[str, Any]) -> ImportSummary:
    events, seconds = int(data["events"]), float(data["seconds"])
    before, peak = int(data["api_rss_before_kib"]), int(data["api_rss_max_kib"])
    return ImportSummary(
        name=str(data["name"]),
        events=events,
        status=int(data["status"]),
        created=int(data["created"]),
        updated=int(data["updated"]),
        unchanged=int(data["unchanged"]),
        skipped=int(data["skipped"]),
        seconds=seconds,
        per_event_ms=seconds * 1000 / events if events else 0.0,
        api_growth_mib=(peak - before) / KIB_PER_MIB,
        api_max_mib=peak / KIB_PER_MIB,
        child_max_mib=_mib(data["child_maxrss_kib"]),
    )


def import_checks(summary: ImportSummary) -> list[Check]:
    came_in = summary.created + summary.updated + summary.unchanged
    met = summary.status == 200 and summary.skipped == 0 and came_in == summary.events
    detail = f"status {summary.status}, {came_in} of {summary.events} in, {summary.skipped} skipped"
    return [Check(f"{summary.name}_all_in", met, detail)]


def render_reminders(number: int, data: Mapping[str, Any]) -> tuple[list[str], list[Check]]:
    s = reminder_summary(data)
    rows = [
        "| run | due | notifications | fired | sent per worker | first s | p50 s | p95 s"
        " | last s | worker RSS max MiB | ready before due s |",
        "|---|---|---|---|---|---|---|---|---|---|---|",
        f"| {number} | {s.due} | {s.notifications} | {s.fired}"
        f" | {'/'.join(str(n) for n in s.per_worker)} | {_shown(s.first_s, '.2f')}"
        f" | {_shown(s.p50_s, '.2f')} | {_shown(s.p95_s, '.2f')} | {_shown(s.last_s, '.2f')}"
        f" | {s.rss_max_mib:.1f} | {_shown(s.ready_before_due_s, '.1f')} |",
    ]
    return rows, reminder_checks(s)


def render_sync(number: int, rounds: Sequence[Mapping[str, Any]]) -> tuple[list[str], list[Check]]:
    rows = [
        "| round | run | accounts | synced | failed | waited s | s | ms per account"
        " | connections max | worker RSS start MiB | worker RSS max MiB | child max MiB"
        " | events |",
        "|---|---|---|---|---|---|---|---|---|---|---|---|---|",
    ]
    found: list[Check] = []
    for data in rounds:
        s = sync_summary(data)
        rows.append(
            f"| {s.name} | {number} | {s.accounts} | {s.synced} | {s.failed}"
            f" | {_shown(s.waited_s, '.1f')} | {s.seconds:.1f} | {s.per_account_ms:.1f}"
            f" | {s.connections_max} | {s.rss_start_mib:.1f} | {s.rss_max_mib:.1f}"
            f" | {_shown(s.children_max_mib, '.1f')} | {s.events} |"
        )
        found += sync_checks(s)
    return rows, found


def render_imports(
    number: int, imports: Sequence[Mapping[str, Any]]
) -> tuple[list[str], list[Check]]:
    rows = [
        "| import | run | events | status | created | updated | unchanged | skipped | s"
        " | ms per event | API growth MiB | API RSS max MiB | child max MiB |",
        "|---|---|---|---|---|---|---|---|---|---|---|---|---|",
    ]
    found: list[Check] = []
    for data in imports:
        s = import_summary(data)
        rows.append(
            f"| {s.name} | {number} | {s.events} | {s.status} | {s.created} | {s.updated}"
            f" | {s.unchanged} | {s.skipped} | {s.seconds:.1f} | {s.per_event_ms:.2f}"
            f" | {s.api_growth_mib:.1f} | {s.api_max_mib:.1f} | {_shown(s.child_max_mib, '.1f')} |"
        )
        found += import_checks(s)
    return rows, found
