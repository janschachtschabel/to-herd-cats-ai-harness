"""The processes of the calendar's measurement (plan M10 Task 23,
scripts/measure_calendar_procs.py): a child's memory is its own peak, read while it
runs, never the measuring process's (review R23-1). Needs neither a database nor a
server; Linux only (`/proc`)."""

import subprocess
import sys
import time

from scripts import measure_calendar_procs as procs

GROWS = "b = bytearray(80 * 1024 * 1024); b[::4096] = b'x' * len(b[::4096]); import time; time.sleep(1.5)"


def test_a_childs_peak_is_its_own() -> None:
    """While the parent holds 200 MiB, a child that touched 80 MiB reports about 80 MiB
    (its VmHWM after the exec), not the parent's resident set."""
    ballast = bytearray(200 * 1024 * 1024)
    ballast[::4096] = b"x" * len(ballast[::4096])
    child = subprocess.Popen([sys.executable, "-c", GROWS])  # noqa: S603 - this interpreter
    try:
        peak = 0
        deadline = time.monotonic() + 1.2
        while time.monotonic() < deadline:
            peak = max(peak, procs.children_peak_kib(procs.os.getpid()))
            time.sleep(0.02)
    finally:
        child.wait()
    assert 80 * 1024 <= peak < 160 * 1024, f"{peak / 1024:.0f} MiB"
    assert len(ballast) > 0


def test_no_child_no_peak() -> None:
    assert procs.children_peak_kib(procs.os.getpid()) == 0


def test_a_sync_round_runs_from_its_first_claim_to_its_last_finish() -> None:
    """A round's duration leaves out the loop's idle poll (review R23-2): it starts at
    the first claim (the lease set, `leased_until` − `LEASE`) and ends at the last
    finish (`next_sync_at` − the interval); the wait from due to the claim is apart."""
    from datetime import UTC, datetime, timedelta

    from scripts import measure_calendar_sync as sync

    since = datetime(2026, 12, 3, 12, 0, tzinfo=UTC)
    claims = [since + timedelta(seconds=s) for s in (12.5, 12.5, 14.0)]
    finishes = [since + timedelta(seconds=s) for s in (13.0, 20.25, 16.0)]
    assert sync.span_of(since, claims, finishes) == (12.5, 7.75)
    assert sync.span_of(since, [], finishes) == (None, 20.25)  # no claim seen: from due
