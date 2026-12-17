"""The intake of team mailboxes (plan M11 Task 23, decision 17; review M11b MB-7):
`MAILBOXES` (100) team mailboxes with their intake on, each finding `MAILS` (5) new
mails on an IMAP stub that answers each connection after `report.STUB_DELAY_MS`, polled
by one worker process (`HERD_ROLE=worker`, `HERD_MAIL_POLL_MINUTES` = `--interval`,
production's 5 by default) as production does (`worker/mail_poll.MailPoll`,
`MAIL_AT_ONCE` at a time, a round waiting for its slowest).

- `intake`: every mailbox on that stub;
- `intake_slow`: `SLOW` (8) of them, spread among the rest, on a second stub that
  answers each connection after `SLOW_SECONDS` (10 s: within every deadline, so nothing
  fails, but one poll of 1 + 5 calls takes a minute, its `SHARE`).

All are made due at one instant; every `EVERY` seconds the run reads what
`herd_mail_poll_lag_seconds` reads (`MailGaugeRepository.oldest_poll_due`: the longest a
due mailbox no poll holds has waited), the tickets made and the mailboxes polled, until
every mail is a ticket and every mailbox was polled once (at most `--interval` × 3).
`lag_intervals` is the largest lag in intervals; `first_pass_s` when the last mailbox
finished its first poll. Earlier runs' intakes are switched off first."""

import argparse
import asyncio
import os
import secrets
import shutil
import tempfile
import uuid
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

from pydantic import SecretStr
from sqlalchemy import func, select, update

from app.core.config import get_settings
from app.core.db import Database
from app.modules.mail.gauge_repository import MailGaugeRepository
from app.modules.mail.models import Mailbox
from app.modules.mail.ref_models import MailRef
from scripts.measure_calendar_app import context_of, migrated
from scripts.measure_calendar_procs import SECRET_KEY, Sampler
from scripts.measure_mail_app import mail_env, running, start_process, start_stub, trust
from scripts.measure_mail_report import STUB_DELAY_MS
from scripts.measure_mail_seed import intake_mailboxes, people, stop_earlier_intakes, utc_now

MAILBOXES, MAILS, SLOW, SLOW_SECONDS = 100, 5, 8, 10
EVERY = 0.5


async def _seed(database: Database, places: list[Any], now: datetime) -> list[uuid.UUID]:
    async with database.session_factory() as session, session.begin():
        await stop_earlier_intakes(session)
        _, (moderator,) = await people(session, 1, secrets.token_urlsafe(16), admin=True)
        return await intake_mailboxes(session, moderator.user, places, now)


async def _state(
    database: Database, ids: list[uuid.UUID]
) -> tuple[float, int, int, datetime | None]:
    """The lag now (s), tickets made, mailboxes polled, the latest first poll."""
    async with database.session_factory() as session:
        now = utc_now()
        oldest = await MailGaugeRepository(session).oldest_poll_due(now)
        tickets = await session.scalar(
            select(func.count())
            .select_from(MailRef)
            .where(MailRef.mailbox_id.in_(ids), MailRef.ticket_id.is_not(None))
        )
        polled, last = (
            await session.execute(
                select(func.count(Mailbox.last_polled_at), func.max(Mailbox.last_polled_at)).where(
                    Mailbox.id.in_(ids)
                )
            )
        ).one()
    lag = max((now - oldest).total_seconds(), 0.0) if oldest is not None else 0.0
    return lag, int(tickets or 0), int(polled), last


async def measure(args: argparse.Namespace) -> dict[str, Any]:
    os.environ["HERD_SECRET_KEY"] = SECRET_KEY
    get_settings().secret_key = SecretStr(SECRET_KEY)
    database = Database(args.database_url)
    await migrated(database)
    logs = Path(tempfile.mkdtemp(prefix="measure-intake-"))
    context = await context_of(database, args.head)
    interval = args.interval * 60
    since_mails = utc_now() - timedelta(seconds=5)  # the stubs' mails arrive after it
    with running() as started:
        mails = ("--mails", str(MAILS), "--mail-bytes", "4096")
        stubs = [await start_stub(started, logs, "--delay-ms", str(STUB_DELAY_MS), *mails)]
        places = [stubs[0].where] * MAILBOXES
        if args.command == "intake_slow":
            stubs.append(
                await start_stub(started, logs, "--delay-ms", str(SLOW_SECONDS * 1000), *mails)
            )
            step = MAILBOXES // SLOW
            for n in range(SLOW):
                places[n * step + step // 2] = stubs[1].where
        ids = await _seed(database, places, since_mails)
        env = mail_env(
            logs, trust(stubs, logs), HERD_ROLE="worker", HERD_MAIL_POLL_MINUTES=str(args.interval)
        )
        worker = await start_process(started, args.database_url, args.port, logs, env)
        sampler = Sampler(args.database_url, [worker.pid]).start()
        async with database.session_factory() as session, session.begin():
            await session.execute(
                update(Mailbox).where(Mailbox.id.in_(ids)).values(next_poll_at=func.now())
            )
        since = utc_now()
        loop = asyncio.get_running_loop()
        begun, lags = loop.time(), []
        tickets = polled = 0
        last: datetime | None = None
        while loop.time() - begun < interval * 3:
            lag, tickets, polled, last = await _state(database, ids)
            lags.append(lag)
            if tickets >= MAILBOXES * MAILS and polled >= MAILBOXES:
                break
            await asyncio.sleep(EVERY)
        await sampler.stop()
        sampled = sampler.window(0)
        async with database.session_factory() as session, session.begin():
            await session.execute(update(Mailbox).where(Mailbox.id.in_(ids)).values(intake=False))
    await database.dispose()
    shutil.rmtree(logs, ignore_errors=True)
    lag_max = max(lags, default=0.0)
    values = {
        "interval_s": float(interval),
        "lag_max_s": lag_max,
        "lag_intervals": lag_max / interval,
        "tickets": float(tickets),
        "tickets_missing": float(MAILBOXES * MAILS - tickets),
        "mailboxes_polled": float(polled),
        "first_pass_s": (last - since).total_seconds() if last is not None else -1.0,
        "worker_rss_peak_mib": sampled.rss_max.get(worker.pid, 0) / 1024,
        "connections_max": float(max(sampled.connections, default=0)),
    }
    context.update(
        load_average_after=round(os.getloadavg()[0], 2),
        stub_delay_ms=STUB_DELAY_MS,
        mailboxes=MAILBOXES,
        mails_each=MAILS,
        slow=SLOW if args.command == "intake_slow" else 0,
        slow_seconds=SLOW_SECONDS,
    )
    return {"context": context, "cases": {}, "values": values}
