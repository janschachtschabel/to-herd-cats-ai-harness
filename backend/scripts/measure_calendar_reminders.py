"""1,000 reminders due at once, fired by worker processes (plan M10 Task 23, decision 8).

    HERD_MEASURE_DATABASE_URL=… uv run python -m scripts.measure_calendar reminders \
        --out run.json [--workers 3] [--reminders 1000] [--port 22300]

An organisation of its own (`measure_calendar_people`): 20 people, each with her
personal calendar holding `--reminders` / 20 single events that all begin at the same
instant, each with its organiser's reminder, written straight into the database and due
far ahead (`PARKED`). Then `--workers` worker processes start (`python -m app.launch`,
`HERD_ROLE=worker`, internal ports from `--port`); once every one is ready and sampled,
one UPDATE makes all reminders due `DUE_IN` seconds later (review R23-6: no worker's
start-up falls into the measured time, and how long before the due time they were
ready is recorded). Their due loops fire what comes due (`SKIP LOCKED`, one transaction
per reminder) and the run waits until every reminder fired (at most `WAIT_SECONDS`),
then `SETTLE` seconds more, so a second firing would show.

Recorded: the reminders due, the `event_reminder` notifications made, the reminders
that moved past their occurrence (`reminded_for`), each worker's
`herd_calendar_reminders_total{outcome="sent"}` and resident memory (at its start and
at most), and each notification's delay after the due time (`created_at` − due: the
last one is the duration). The database connections are sampled too: the workers' and
this process's own pool.
"""

import argparse
import asyncio
import os
import shutil
import tempfile
import uuid
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

from sqlalchemy import func, insert, select, update

from app.core.clock import SystemClock
from app.core.db import Database
from app.modules.calendars.event_models import CalendarEvent
from app.modules.calendars.reminder_models import CalendarEventReminder
from app.modules.messaging.notification_models import Notification, NotificationReason
from scripts.measure_calendar_app import context_of, migrated
from scripts.measure_calendar_events import single_at
from scripts.measure_calendar_people import calendar_of, organisation
from scripts.measure_calendar_procs import Sampler, counter, ready, start_worker, stop

PEOPLE = 20
MINUTES = 10
PARKED = timedelta(hours=2)  # the events' start after seeding: nothing due meanwhile
DUE_IN = timedelta(seconds=5)  # from every worker ready to the due time
SAMPLED_SECONDS = 10.0
WAIT_SECONDS = 600.0
SETTLE = 3.0
SENT = ("herd_calendar_reminders_total", 'outcome="sent"')


async def _seed(database: Database, count: int) -> uuid.UUID:
    """The organisation; its reminders are due when their events are, `PARKED` ahead."""
    now = SystemClock().now()
    occurs = now.replace(microsecond=0) + PARKED  # events are whole seconds
    async with database.session_factory() as session, session.begin():
        org_id, people = await organisation(session, "Erinnerungen", PEOPLE, now)
        calendars = [await calendar_of(session, org_id, p.space_id) for p in people]
        events, reminders = [], []
        for n in range(count):
            person = people[n % PEOPLE]
            row = single_at(org_id, calendars[n % PEOPLE], person.user.id, occurs, 60)
            events.append(row)
            reminders.append(
                {
                    "org_id": org_id,
                    "event_id": row["id"],
                    "user_id": person.user.id,
                    "minutes": MINUTES,
                    "next_at": occurs - timedelta(minutes=MINUTES),
                    "occurs_at": occurs,
                }
            )
        for i in range(0, count, 1000):
            await session.execute(insert(CalendarEvent), events[i : i + 1000])
            await session.execute(insert(CalendarEventReminder), reminders[i : i + 1000])
    return org_id


async def _make_due(database: Database, org_id: uuid.UUID) -> datetime:
    """Every reminder of the run due at once, `DUE_IN` from now (whole seconds)."""
    due = SystemClock().now().replace(microsecond=0) + DUE_IN + timedelta(seconds=1)
    async with database.session_factory() as session, session.begin():
        await session.execute(
            update(CalendarEventReminder)
            .where(CalendarEventReminder.org_id == org_id)
            .values(next_at=due)
        )
    return due


async def _sampled(sampler: Sampler, pids: list[int]) -> dict[int, int]:
    """Each worker's first resident set, once the sampler has one for every worker."""
    deadline = asyncio.get_running_loop().time() + SAMPLED_SECONDS
    while not all(sampler.rss.get(pid) for pid in pids):
        if asyncio.get_running_loop().time() > deadline:
            raise SystemExit("the sampler took no sample of the workers")
        await asyncio.sleep(0.05)
    return {pid: sampler.rss[pid][0] for pid in pids}


async def _counts(database: Database, org_id: uuid.UUID) -> tuple[int, int]:
    async with database.session_factory() as session:
        told = await session.scalar(
            select(func.count())
            .select_from(Notification)
            .where(
                Notification.org_id == org_id,
                Notification.reason == NotificationReason.EVENT_REMINDER,
            )
        )
        fired = await session.scalar(
            select(func.count())
            .select_from(CalendarEventReminder)
            .where(
                CalendarEventReminder.org_id == org_id,
                CalendarEventReminder.reminded_for.is_not(None),
            )
        )
    return int(told or 0), int(fired or 0)


async def _delays(database: Database, org_id: uuid.UUID, due: datetime) -> list[float]:
    async with database.session_factory() as session:
        made = await session.scalars(
            select(Notification.created_at).where(
                Notification.org_id == org_id,
                Notification.reason == NotificationReason.EVENT_REMINDER,
            )
        )
        return sorted((at - due).total_seconds() for at in made)


async def measure(args: argparse.Namespace) -> dict[str, Any]:
    database = Database(args.database_url)
    await migrated(database)
    org_id = await _seed(database, args.reminders)
    context = await context_of(database, args.head)
    logs = Path(tempfile.mkdtemp(prefix="measure-reminders-"))
    workers = [
        start_worker(args.database_url, args.port + i, logs, {"HERD_DATA_DIR": str(logs)})
        for i in range(args.workers)
    ]
    try:
        await asyncio.gather(*(ready(w) for w in workers))
        sampler = Sampler(args.database_url, [w.pid for w in workers]).start()
        started = await _sampled(sampler, [w.pid for w in workers])  # nothing due yet
        due = await _make_due(database, org_id)
        ready_before_due = (due - SystemClock().now()).total_seconds()
        deadline = asyncio.get_running_loop().time() + WAIT_SECONDS
        told = fired = 0
        while asyncio.get_running_loop().time() < deadline:
            told, fired = await _counts(database, org_id)
            if fired >= args.reminders and told >= args.reminders:
                break
            await asyncio.sleep(0.25)
        await asyncio.sleep(SETTLE)
        told, fired = await _counts(database, org_id)
        sent = [await counter(w, *SENT) for w in workers]
        await sampler.stop()
        sampled = sampler.window(0)
    finally:
        for w in workers:
            stop(w)
    delays = await _delays(database, org_id, due)
    await database.dispose()
    shutil.rmtree(logs, ignore_errors=True)
    context["load_average_after"] = round(os.getloadavg()[0], 2)
    context["workers"] = args.workers
    context["due_at"] = due.astimezone(UTC).isoformat()
    return {
        "context": context,
        "reminders": {
            "due": args.reminders,
            "notifications": told,
            "reminders_fired": fired,
            "workers": [
                {
                    "sent": int(n),
                    "rss_start_kib": started[w.pid],
                    "rss_max_kib": sampled.rss_max[w.pid],
                }
                for w, n in zip(workers, sent, strict=True)
            ],
            "connections": sampled.connections,
            "delays_s": delays,
            "ready_before_due_s": ready_before_due,
        },
    }
