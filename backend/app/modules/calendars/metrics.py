"""Metrics of calendars (spec 12.3), in the application's registry."""

import re
from collections.abc import Mapping

from prometheus_client import Counter
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import after_commit
from app.core.metrics import REGISTRY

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
    "Events of imported .ics files left out, by code (ical.*: the reason, as the "
    "import's answer names it).",
    ["code"],
    registry=REGISTRY,
)

_SKIP_CODE = re.compile(r"ical\.[a-z_]{1,48}")


def count_skipped(session: AsyncSession, skipped: Mapping[str, int]) -> None:
    """Count an import's skipped events by code once its transaction committed; a code
    off the `ical.*` form (none is) counts as `ical.other`, so no label grows."""

    async def count(_: AsyncSession) -> None:
        for code, n in skipped.items():
            label = code if _SKIP_CODE.fullmatch(code) else "ical.other"
            IMPORT_SKIPPED.labels(code=label).inc(n)

    if skipped:
        after_commit(session, count)
