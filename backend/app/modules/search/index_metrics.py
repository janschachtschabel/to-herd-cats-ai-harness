"""Metrics of the semantic index's jobs (plan M5 rest, task 11), in the application's
registry. Labels are fixed words only, never an id or a text. Every outcome is made at
import, so `increase()` sees the first one."""

from prometheus_client import Counter

from app.core.metrics import REGISTRY

OUTCOMES = ("indexed", "unchanged", "removed", "changed", "lost", "retried", "failed")

JOBS = Counter(
    "herd_index_jobs",
    "Jobs of the semantic index worked by the worker, by outcome: indexed (chunks "
    "written), unchanged (its chunks stood at the text as it is), removed (the source is "
    "gone or may not be indexed: its chunks went), changed (the source or the job changed "
    "while it was embedded, or was being changed; due again), lost (the lease ran out, or "
    "the job went with its source), retried (the model or writing failed; due again "
    "later), failed (given up: at the third failure in a generation being built, after a "
    "day of tries in the one in use, where the job was dropped).",
    ["outcome"],
    registry=REGISTRY,
)
for _outcome in OUTCOMES:
    JOBS.labels(outcome=_outcome)


def counted(outcome: str) -> None:
    """Count one outcome (after its transaction committed)."""
    if outcome not in OUTCOMES:
        raise ValueError("an unknown outcome")
    JOBS.labels(outcome=outcome).inc()
