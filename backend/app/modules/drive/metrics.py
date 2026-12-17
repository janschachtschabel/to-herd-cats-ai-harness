"""Metrics of Drive (plan M11 task 21, spec 12.3), in the application's registry. Labels
are fixed words only: an operation and an outcome (`ok`, `missing` or the word of a
fixed code); never a file's id or name, an account or a host (I1)."""

import re

from prometheus_client import Counter

from app.core.metrics import REGISTRY

CALLS = Counter(
    "herd_drive_calls",
    "Requests to the Google Drive API (API and worker) by operation (about, get, list, "
    "export, download) and outcome: ok, missing (Google does not know the file or lets "
    "this access not read it), or the failure's code without its `google.` prefix "
    "(timeout, unreachable, blocked, tls, throttled, not_authorized, too_large, "
    "http_4xx, http_5xx, ...; failed for any other).",
    ["op", "outcome"],
    registry=REGISTRY,
)

OPS = frozenset({"about", "get", "list", "export", "download"})
OUTCOMES = frozenset(
    {"ok", "missing", "failed", "http_4xx", "http_5xx"}
    | {"timeout", "unreachable", "blocked", "tls", "encoding", "throttled", "too_large"}
    | {"not_authorized", "unavailable", "origin_refused", "account_refused"}
    | {"invalid_answer", "wrong_purpose", "credential_unreadable"}
    | {"credential_unavailable", "secret_key_missing"}
)
_HTTP = re.compile(r"google\.http_([45])\d\d")


def outcome_of(code: str) -> str:
    """The label for a failure's code: a fixed word, `failed` for anything else."""
    status = _HTTP.fullmatch(code)
    if status is not None:
        return f"http_{status.group(1)}xx"
    word = code.removeprefix("google.")
    return word if code.startswith("google.") and word in OUTCOMES else "failed"


def call(op: str, outcome: str) -> None:
    assert op in OPS and outcome in OUTCOMES
    CALLS.labels(op=op, outcome=outcome).inc()
