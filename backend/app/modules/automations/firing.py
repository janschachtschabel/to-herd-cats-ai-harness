"""Firing a due automation (plan M7 decisions 1 to 7, 9, 10, 13): what the due loop
does with one term, in the caller's transaction, so that the term's run (or the note
that it was skipped), its row in the log and the automation's next term commit
together or not at all. Any number of workers may fire at once: the automation's
row is locked while its term fires (`claim_due`) and the log takes a term once.

- A heartbeat's term taken up after its window closed (an outage): no run,
  `skipped_off_hours` (`heartbeats.py`).
- An event rule is due only while counted events wait for its quiet time's end: it
  fires them together (`event_rules.fire_waiting`). One held up as before is a look of
  its own, in a transaction of its own and counted toward the batch like a term.
- Otherwise the term fires (`term.fire`: the checks, the run, the log row, the
  system entry).

A `once` is done after its term, whatever the outcome; a recurring automation takes
the first term after "now" (`terms.next_term`), a heartbeat the next in its active
hours (`heartbeat_terms.py`), so after an outage either fires once for all the terms
it missed. A term at which the automation was paused keeps it.

A term whose transaction fails (any bug or bad row) would stay the most overdue and
hold every term behind it: the due loop sets its automation aside (`set_aside`, in a
transaction of its own; review M7, finding 3): its next term SET_ASIDE_FIRST later,
doubling with every failure in a row (`term_errors`) up to SET_ASIDE_MAX. A logged
term ends the streak (`AutomationRepository.log`).

The due loop (`app/worker/due.py`, `DueLoop.pass_once`) fires due terms one per
transaction, at most `due.BATCH` per round, so a stop request is seen between batches.
A transaction that fails before the term is claimed (a lost connection) leaves it due
as it was: the next round, here or in another worker, fires it. One that fails once the
term is claimed sets its automation aside (logged with ids and the error's class only,
counted in `herd_automation_terms_set_aside_total`), and the round goes on with the
next term. Runs it starts are queued; the run loop takes them up like any other.
"""

import uuid
from collections.abc import Callable
from datetime import datetime, timedelta

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.automations import event_rules, heartbeats, live, terms
from app.modules.automations.models import Automation, AutomationKind, FiringOutcome
from app.modules.automations.repository import AutomationRepository, claim_due, claim_failed
from app.modules.automations.term import Fired, fire

__all__ = ["Fired", "fire_next", "set_aside"]

SET_ASIDE_FIRST = timedelta(minutes=1)
SET_ASIDE_MAX = timedelta(hours=1)

Claimed = Callable[[uuid.UUID, datetime], None]


async def fire_next(
    session: AsyncSession, now: datetime, *, claimed: Claimed | None = None
) -> Fired | bool | None:
    """Fire the most overdue automation due at `now` that no other worker holds; None:
    none is due; True: an event rule was looked at whose events go on waiting (or none
    waited any more), and it is due later. The caller commits. `claimed` hears of the
    automation taken and its term, so a caller whose transaction fails knows which to
    set aside."""
    automation = await claim_due(session, now)
    if automation is None:
        return None
    assert automation.next_due_at is not None  # an active automation has a term
    due_at = automation.next_due_at
    if claimed is not None:
        claimed(automation.id, due_at)
    if automation.kind == AutomationKind.EVENT:
        return await event_rules.fire_waiting(session, automation, now) or True
    automations = AutomationRepository(session, automation.org_id)
    if heartbeats.off_hours(automation, due_at, now):
        outcome = FiringOutcome.SKIPPED_OFF_HOURS
        await automations.log(automation, due_at, now, outcome)
        await live.fired(session, automation)
        await automations.advance(automation, _next_due(automation, now))
        return Fired(automation.id, due_at, outcome, None)
    fired = await fire(session, automation, due_at, now)
    if fired.paused is None:
        await automations.advance(automation, _next_due(automation, now))
    return fired


def _next_due(automation: Automation, now: datetime) -> datetime | None:
    if automation.kind == AutomationKind.ONCE:
        return None
    if automation.kind == AutomationKind.HEARTBEAT:
        return heartbeats.next_term(automation, now)
    assert automation.cron is not None and automation.time_zone is not None
    return terms.next_term(automation.cron, automation.time_zone, now)


async def set_aside(
    session: AsyncSession, automation_id: uuid.UUID, due_at: datetime, now: datetime
) -> bool:
    """Its term at `due_at` could not fire: try again a backoff later (the caller
    commits). False: it is no longer due then, or another worker holds it."""
    automation = await claim_failed(session, automation_id, due_at)
    if automation is None:
        return False
    automation.term_errors += 1
    doublings = min(automation.term_errors - 1, 16)  # past the bound anyway
    wait = min(SET_ASIDE_FIRST * 2**doublings, SET_ASIDE_MAX)
    automation.next_due_at = now + wait
    await session.flush()
    return True
