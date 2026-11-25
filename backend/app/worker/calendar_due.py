"""The calendar's part of the due loop (plan M10 decision 8): reminders that have come
due fire here, exactly once across any number of workers.

A round fires due reminders one per transaction (`calendars/reminder_firing.py`: the
reminder locked `FOR UPDATE SKIP LOCKED`, its notification and its next due time
committed together), at most BATCH, so a stop request is seen between batches. A
transaction that fails before a reminder is claimed (a lost connection) leaves it due:
the next round, here or in another worker, fires it. One that fails once a reminder is
claimed sets that reminder aside (`reminder_firing.set_aside`, in a transaction of its
own: due again a backoff later; logged with ids and the error's class only, counted as
`set_aside`), so one reminder that cannot fire holds no other and the loop does not
spin on it (review M10 task 6, R6-5). A reminder whose event is held (`held`: a
deletion under way) and one whose setting aside found it changed are passed over for
the rest of the round. What fired is counted after the commit
(`herd_calendar_reminders_total`, by outcome; `held` is not counted).

Never a network call: everything it needs is in the database. In maintenance
(`paused`) a round does nothing. The time comes from a `Clock` (`app.core.clock`).
`DueLoop` (`due.py`) runs a round in each of its rounds.
"""

import logging
import uuid
from collections.abc import Callable
from datetime import datetime

from app.core.clock import SYSTEM_CLOCK, Clock
from app.core.db import Database
from app.modules.calendars.metrics import REMINDERS
from app.modules.calendars.reminder_firing import Fired, fire_next, set_aside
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
        be due (never after a round that fired none: held or set aside, the loop would
        spin). The first error before any claim is raised (`serve` waits)."""
        if self.paused():
            return False
        tried, progressed, passed = 0, False, set[uuid.UUID]()
        while tried < BATCH:
            fired = await self.fire_one(passed)
            if fired is None:
                return False
            if fired.outcome in ("held", "set_aside"):
                passed.add(fired.reminder_id)
            else:
                progressed = True
            tried += 1
        return progressed  # a round that fired none waits for the loop's next tick

    async def fire_one(self, skip: set[uuid.UUID] | None = None) -> Fired | None:
        """One due reminder fired and committed (or set aside: outcome `set_aside`);
        None: none is due."""
        held: list[tuple[uuid.UUID, datetime]] = []
        try:
            async with self.database.session_factory() as session, session.begin():
                fired = await fire_next(
                    session,
                    self.clock.now(),
                    skip=skip or (),
                    claimed=lambda r, d: held.append((r, d)),
                )
        except Exception as exc:
            if not held:
                raise  # nothing claimed (the claim, the connection): `serve` waits
            reminder_id, due_at = held[-1]
            logger.warning(
                "calendar.reminder_failed",
                extra={"reminder_id": str(reminder_id), "error": type(exc).__name__},
            )
            async with self.database.session_factory() as session, session.begin():
                aside = await set_aside(session, reminder_id, due_at, self.clock.now())
            if aside:  # committed
                REMINDERS.labels(outcome="set_aside").inc()
            return Fired(reminder_id, "set_aside")
        if fired is not None and fired.outcome != "held":  # committed
            REMINDERS.labels(outcome=fired.outcome).inc()
        return fired
