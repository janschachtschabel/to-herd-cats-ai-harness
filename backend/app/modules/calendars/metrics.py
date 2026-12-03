"""Metrics of calendars (spec 12.3), in the application's registry."""

from collections.abc import Mapping

from prometheus_client import Counter
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import after_commit
from app.core.metrics import REGISTRY
from app.modules.calendars.ical.problems import CODES

WINDOW_TOO_DENSE = Counter(
    "herd_calendar_window_too_dense",
    "Event windows refused because they held more occurrences than one call lists "
    "(422 calendar.window_too_dense).",
    registry=REGISTRY,
)

REMINDERS = Counter(
    "herd_calendar_reminders",
    "Reminders the due loop fired, by outcome: sent (a notification), past (its "
    "occurrence was over: skipped), gone (its person no longer sees the event: deleted), "
    "set_aside (its firing failed: due again after a backoff).",
    ["outcome"],
    registry=REGISTRY,
)

FREEBUSY_LIMITED = Counter(
    "herd_calendar_freebusy_limited",
    "Free/busy and free-slot queries refused because the asker made 60 in 10 minutes "
    "(429 calendar.freebusy_limited).",
    registry=REGISTRY,
)

SUBSCRIPTION_FETCHES = Counter(
    "herd_calendar_subscription_fetches",
    "Fetches of calendar subscriptions the worker made, by outcome: fetched (read and "
    "written), not_modified (304), unchanged (a first answer without events: nothing "
    "written until the next one is empty too), failed (the code is kept on the subscription), "
    "paused (failed for the fifth time in a row: paused, its moderators told), busy (the "
    "process's import slots were full: due again soon, not counted as a failure).",
    ["outcome"],
    registry=REGISTRY,
)

FEED_REQUESTS = Counter(
    "herd_calendar_feed_requests",
    "Fetches of calendar feeds by calendar clients, by outcome: served, denied (401: a "
    "wrong, revoked or unknown token, a locked address, feeds switched off), limited "
    "(429: 30 fetches of one feed in 10 minutes), unavailable (503: a busy-only feed "
    "without HERD_SECRET_KEY).",
    ["outcome"],
    registry=REGISTRY,
)

IMPORT_SKIPPED = Counter(
    "herd_calendar_import_skipped",
    "Events of imported .ics files left out or cut, by code (ical.*: the reason, as the "
    "import's answer names it; a code the import does not know counts as other).",
    ["code"],
    registry=REGISTRY,
)

OTHER = "other"  # a code that is none of the import's (review R21-4)


def skip_label(code: str) -> str:
    """`code` when the import knows it (`problems.CODES`, `importing.IMPORT_CODES`),
    else `OTHER`: the reader's codes come back from its child process as JSON, so a
    label never takes a string as it comes."""
    from app.modules.calendars.importing import IMPORT_CODES  # noqa: PLC0415 (it imports us)

    return code if code in CODES or code in IMPORT_CODES else OTHER


def count_skipped(session: AsyncSession, skipped: Mapping[str, int]) -> None:
    """Count an import's left-out and cut events by code once its transaction
    committed (`skip_label`: the label set is the import's codes and `other`)."""

    async def count(_: AsyncSession) -> None:
        for code, n in skipped.items():
            IMPORT_SKIPPED.labels(code=skip_label(code)).inc(n)

    if skipped:
        after_commit(session, count)
