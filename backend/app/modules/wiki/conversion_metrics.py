"""Metrics of attachments' conversions (plan M5 rest, decision 11), in the application's
registry. Labels are fixed words only, never an id, a file name or a byte of a file
(U1). Every outcome is made at import, so `increase()` sees the first one."""

from prometheus_client import Counter

from app.core.metrics import REGISTRY

OUTCOMES = (
    "done",
    "too_large",
    "too_costly",
    "empty",
    "protected",
    "unavailable",
    "error",
    "retried",
)

CONVERSIONS = Counter(
    "herd_conversions",
    "Conversions of attachments to Markdown by the worker, by outcome: done, too_large "
    "(over HERD_CONVERT_MAX_BYTES), too_costly (the child hit its limits or failed), "
    "empty (no text), protected (it asks for a password), unavailable (the storage "
    "failed for the fifth time), error (an unexpected failure for the fifth time), "
    "retried (the storage or something unexpected failed; due again later).",
    ["outcome"],
    registry=REGISTRY,
)
for _outcome in OUTCOMES:
    CONVERSIONS.labels(outcome=_outcome)


def converted(outcome: str) -> None:
    """Count one outcome (after its transaction committed)."""
    if outcome not in OUTCOMES:
        raise ValueError("an unknown outcome")
    CONVERSIONS.labels(outcome=outcome).inc()
