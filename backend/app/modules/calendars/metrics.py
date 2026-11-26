"""Metrics of calendars (spec 12.3), in the application's registry."""

from prometheus_client import Counter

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
