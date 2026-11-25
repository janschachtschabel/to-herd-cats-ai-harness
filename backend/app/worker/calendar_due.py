"""The calendar's part of the due loop (plan M10 decision 8): reminders that have come
due fire here, exactly once across any number of workers.

A round fires due reminders one per transaction (`calendars/reminder_firing.py`: the
reminder locked `FOR UPDATE SKIP LOCKED`, its notification and its next due time
committed together), at most BATCH, so a stop request is seen between batches. A
transaction that fails before a reminder is claimed (a lost connection) leaves it due:
the next round, here or in another worker, fires it. One that fails once a reminder is
claimed leaves it due too, and the round passes that reminder over for its rest
(logged with ids and the error's class only), so one reminder that cannot fire holds no
other. What fired is counted after the commit (`herd_calendar_reminders_total`).

Never a network call: everything it needs is in the database. In maintenance
(`paused`) a round does nothing. The time comes from a `Clock` (`app.core.clock`).
`DueLoop` (`due.py`) runs a round in each of its rounds.
"""

import logging
import uuid
from collections.abc import Callable

from app.core.clock import SYSTEM_CLOCK, Clock
from app.core.db import Database
from app.modules.calendars.metrics import REMINDERS
from app.modules.calendars.reminder_firing import Fired, fire_next
from app.modules.maintenance.cache import in_maintenance

logger = logging.getLogger(__name__)

BATCH = 50


class CalendarDue:
    def __init__(
        self,
        database: Database,
        *,
        clock: Clock = SYSTEM_CLOCK,
        paused: Callable[[], bool] = in_maintenance,
    ) -> None:
        self.database = database
        self.clock = clock
        self.paused = paused

    async def round(self) -> bool:
        """Fire due reminders until none is due or BATCH were tried; whether more may
        be due. The first error before any claim is raised (`serve` waits)."""
        if self.paused():
            return False
        tried, failed = 0, set[uuid.UUID]()
        while tried < BATCH:
            held: list[uuid.UUID] = []
            try:
                fired = await self.fire_one(failed, held.append)
            except Exception as exc:
                if not held:
                    raise
                failed.add(held[-1])
                logger.warning(
                    "calendar.reminder_failed",
                    extra={"reminder_id": str(held[-1]), "error": type(exc).__name__},
                )
                tried += 1
                continue
            if fired is None:
                return False
            tried += 1
        return True

    async def fire_one(
        self,
        skip: set[uuid.UUID] | None = None,
        claimed: Callable[[uuid.UUID], None] | None = None,
    ) -> Fired | None:
        """One due reminder fired and committed; None: none is due."""
        async with self.database.session_factory() as session, session.begin():
            fired = await fire_next(session, self.clock.now(), skip=skip or (), claimed=claimed)
        if fired is not None:  # committed
            REMINDERS.labels(outcome=fired.outcome).inc()
        return fired
