"""Metrics of mail (plan M11 task 12, spec 12.3), in the application's registry. Labels
are fixed words only: a provider (`imap`, `gmail`), an operation, an outcome (`ok` or
the word of a fixed code); never a host, an address, a subject or an id (I1)."""

from prometheus_client import Counter, Gauge

from app.core.metrics import REGISTRY
from app.modules.mail.provider import CODES, MailFailed

PROVIDER_CALLS = Counter(
    "herd_mail_provider_calls",
    "Calls of a mail provider (imap, gmail) by operation (list, search, fetch_text, "
    "fetch_to, send, file_sent) and outcome: ok, busy (the gate or the wire's threads were "
    "full: nothing asked), or the failure's code without its `mail.` prefix (timeout, unreachable, "
    "auth_failed, throttled, not_found, too_large, ...).",
    ["provider", "op", "outcome"],
    registry=REGISTRY,
)

PARSES = Counter(
    "herd_mail_parse",
    "Mails read in the reader's child process, by outcome: read (whole), partial (read "
    "with a problem noted: cut, a charset unknown, a limit), head (only the head: too "
    "large or too costly), attachment (one written out), attachment_missing, too_costly "
    "(the child gave up), busy (its slots were full).",
    ["outcome"],
    registry=REGISTRY,
)

SENDS = Counter(
    "herd_mail_sends",
    "Sends of a draft by outcome: sent (the server took it), failed (surely nothing went "
    "out), unknown (it may have gone; nobody sends it again on their own), limited (the "
    "mailbox's 10 in 10 minutes or its day's sends were reached: nothing began).",
    ["outcome"],
    registry=REGISTRY,
)

INTAKE = Counter(
    "herd_mail_intake",
    "What the intake of team mailboxes made of a mail or a poll, by outcome: ticket, "
    "id_reused (a ticket of a mail whose Message-ID another mail had: keyed by its remote "
    "id), reply (posted into its ticket's thread), own (the mailbox's own sent mail), "
    "duplicate (taken before), limited (the hour's 60 tickets reached), skipped (its "
    "fetch or write failed three times), failed (a poll failed), paused (the fifth "
    "failure in a row), throttled (the provider asked to wait), busy (the gate or the "
    "reader was full).",
    ["outcome"],
    registry=REGISTRY,
)

GATE_WAITING = Gauge(
    "herd_mail_gate_waiting",
    "Provider calls waiting for a slot of the mail gate (8 calls at a time per process, 4 "
    "more may wait up to 10 seconds; beyond that 429 mail.busy), summed over processes.",
    registry=REGISTRY,
    multiprocess_mode="livesum",
)

OPS = frozenset({"list", "search", "fetch_text", "fetch_to", "send", "file_sent", "news"})
INTAKE_OUTCOMES = frozenset(
    {"ticket", "id_reused", "reply", "own", "duplicate", "limited", "skipped"}
    | {"failed", "paused", "throttled", "busy"}
)
SEND_OUTCOMES = frozenset({"sent", "failed", "unknown", "limited"})
PARSE_OUTCOMES = frozenset(
    {"read", "partial", "head", "attachment", "attachment_missing", "too_costly", "busy"}
)


def outcome_of(failed: MailFailed | None) -> str:
    if failed is None:
        return "ok"
    code = failed.code if failed.code in CODES else "mail.protocol"
    return code.removeprefix("mail.")


def call(provider: str, op: str, outcome: str) -> None:
    assert op in OPS
    PROVIDER_CALLS.labels(
        provider=provider if provider in ("imap", "gmail") else "other", op=op, outcome=outcome
    ).inc()


def parsed(outcome: str) -> None:
    assert outcome in PARSE_OUTCOMES
    PARSES.labels(outcome=outcome).inc()


def sent(outcome: str) -> None:
    assert outcome in SEND_OUTCOMES
    SENDS.labels(outcome=outcome).inc()


def took(outcome: str) -> None:
    assert outcome in INTAKE_OUTCOMES
    INTAKE.labels(outcome=outcome).inc()


def gate_waiting(change: int) -> None:
    GATE_WAITING.inc(change)


# The outcomes alerts watch exist from the start at 0 (`increase()` sees nothing of a
# series born at 1): every send outcome and every intake outcome.
for _outcome in SEND_OUTCOMES:
    SENDS.labels(outcome=_outcome)
for _outcome in INTAKE_OUTCOMES:
    INTAKE.labels(outcome=_outcome)
