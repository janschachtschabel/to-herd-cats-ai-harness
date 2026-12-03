"""1,000 reminders due at once, fired by worker processes (plan M10 Task 23, decision 8).

    uv run python -m scripts.measure_calendar reminders --database-url URL --out run.json \
        [--workers 3] [--reminders 1000] [--port 22300]

An organisation of its own (`measure_calendar_people`): 20 people, each with her
personal calendar holding `--reminders` / 20 single events that all begin at the same
instant, each with its organiser's reminder 10 minutes before (`next_at` = the due
time, `LEAD` seconds after the rows are written), written straight into the database.
Then `--workers` worker processes start (`python -m app.launch`, `HERD_ROLE=worker`,
internal ports from `--port`), their due loops fire what comes due (`SKIP LOCKED`, one
transaction per reminder) and the run waits until every reminder fired (at most
`WAIT_SECONDS`), then `SETTLE` seconds more, so a second firing would show.

Recorded: the reminders due, the `event_reminder` notifications made, the reminders
that moved past their occurrence (`reminded_for`), each worker's
`herd_calendar_reminders_total{outcome="sent"}` and resident memory (at its start and
at most), and each notification's delay after the due time (`created_at` − due: the
last one is the duration). The workers' database connections are sampled too.
"""

import argparse
import asyncio
import os
import tempfile
import uuid
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

from sqlalchemy import func, insert, select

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
LEAD = timedelta(seconds=20)  # from writing the rows to the due time
WAIT_SECONDS = 600.0
SETTLE = 3.0
SENT = ("herd_calendar_reminders_total", 'outcome="sent"')


async def _seed(database: Database, count: int) -> tuple[uuid.UUID, datetime]:
    """The organisation and the due time."""
    due = SystemClock().now().replace(microsecond=0) + LEAD  # events are whole seconds
    occurs = due + timedelta(minutes=MINUTES)
    async with database.session_factory() as session, session.begin():
        org_id, people = await organisation(session, "Erinnerungen", PEOPLE, due)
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
                    "next_at": due,
                    "occurs_at": occurs,
                }
            )
        for i in range(0, count, 1000):
            await session.execute(insert(CalendarEvent), events[i : i + 1000])
            await session.execute(insert(CalendarEventReminder), reminders[i : i + 1000])
    return org_id, due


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
    context = await context_of(database, args.head)
    org_id, due = await _seed(database, args.reminders)
    await database.dispose()  # the sampler's connection and the workers' alone from here
    logs = Path(tempfile.mkdtemp(prefix="measure-reminders-"))
    workers = [
        start_worker(args.database_url, args.port + i, logs, {"HERD_DATA_DIR": str(logs)})
        for i in range(args.workers)
    ]
    try:
        await asyncio.gather(*(ready(w) for w in workers))
        sampler = Sampler(args.database_url, [w.pid for w in workers]).start()
        await asyncio.sleep(0.3)  # the first sample: each worker ready, nothing due yet
        started = {w.pid: sampler.rss[w.pid][0] for w in workers}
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
        },
    }
