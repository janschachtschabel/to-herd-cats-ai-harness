"""Sync rounds of linked CalDAV accounts against the stub (plan M10 Task 23, decision 13).

    HERD_MEASURE_DATABASE_URL=… uv run python -m scripts.measure_calendar sync \
        --out run.json [--accounts 200] [--events 50] [--port 22300]

The CalDAV stub of the tests runs as a process of its own (`measure_calendar_caldav`,
https on `--port` + 50 for `localhost`) and its calendar „Arbeit“ is given `--events`
events over CalDAV (four in five single events in the coming three months, one in five
weekly series of ten). An organisation of its own: `--accounts` people, each with a
CalDAV access (a header connector of purpose `calendar`, the stub's Basic access, stored
`enc:`), an account and one `two_way` link of an `external` calendar in her personal
space to the stub's calendar, the sync switch on. One worker process
(`HERD_ROLE=worker`, internal port `--port`) syncs them as production does
(`CalendarSync`: `SYNC_AT_ONCE` accounts at a time, each a round of its own).

Three rounds, each by making every account due at once and waiting until each has
synced (due again in `HERD_CALENDAR_SYNC_MINUTES`, set to a day) or failed:
- `first`: the first read of each link (every event of the stub mirrored);
- `again`: nothing changed (the sync token answers nothing new);
- `changed`: `CHANGED` events changed at the stub first (each account reads them).
Recorded per round (review R23-2): the wait from due to the first claim (the loop's idle
poll, up to its 15 s, no work), the duration from the first claim (`leased_until` −
`LEASE`, watched every `CLAIM_POLL` seconds until seen) to the last account's finish
(`next_sync_at` − the interval), the accounts synced and failed, the event rows in the
linked calendars after it, the database connections (the worker's and this process's),
the worker's resident memory (at the round's start, at most) and its parse children's
largest own peak. Earlier measurement runs' accounts are paused first. Mirror copies
(Task 16) are not part of it: no account names a copy link.
"""

import argparse
import asyncio
import os
import shutil
import tempfile
import uuid
from collections.abc import Iterable
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

from pydantic import SecretStr
from sqlalchemy import func, select, update

from app.core.access import actor_for
from app.core.clock import SystemClock
from app.core.config import get_settings
from app.core.db import Database
from app.modules.auth.context import AuthContext
from app.modules.calendars.event_models import CalendarEvent
from app.modules.calendars.models import CalendarKind, CalendarSetting
from app.modules.calendars.sync.models import (
    AccountState,
    CalendarAccount,
    CalendarLink,
    LinkMode,
    Provider,
)
from app.modules.connectors import purposes
from app.modules.connectors.models import AuthKind
from app.modules.orgs.models import Organization
from app.worker.calendar_sync import LEASE
from scripts.measure_calendar_app import context_of, migrated
from scripts.measure_calendar_caldav import BASIC, WORK, put, start_stub, stub_events
from scripts.measure_calendar_people import calendar_of, organisation
from scripts.measure_calendar_procs import SECRET_KEY, Sampler, ready, rss_kib, start_worker, stop

STUB_OFFSET = 50
CHANGED = 5
WAIT_SECONDS = 900.0
SYNC_MINUTES = 1440  # HERD_CALENDAR_SYNC_MINUTES of the worker: due again in a day
INTERVAL = timedelta(minutes=SYNC_MINUTES)
SYNCED_FOR = timedelta(hours=1)  # due later than this after the round: it synced
POLL = 0.25
CLAIM_POLL = 0.02  # until the first claim is seen: a quiet account's round is short


def span_of(
    since: datetime, claims: Iterable[datetime], finishes: Iterable[datetime]
) -> tuple[float | None, float]:
    """(the wait from `since` to the first claim, the seconds from it to the last
    finish); no claim seen: (None, from `since`)."""
    first = min(claims, default=None)
    last = max(finishes)
    if first is None:
        return None, (last - since).total_seconds()
    return (first - since).total_seconds(), (last - first).total_seconds()


async def _seed(database: Database, accounts: int, origin: str) -> uuid.UUID:
    async with database.session_factory() as session, session.begin():
        earlier = select(Organization.id).where(Organization.name.like("Messung %"))
        await session.execute(  # earlier measurement runs' accounts only (review R23-8)
            update(CalendarAccount)
            .where(CalendarAccount.org_id.in_(earlier.scalar_subquery()))
            .values(state=AccountState.PAUSED)
        )
        org_id, people = await organisation(session, "Abgleich", accounts, SystemClock().now())
        session.add(CalendarSetting(org_id=org_id, sync_enabled=True))
        await session.flush()
        later = SystemClock().now() + timedelta(days=1)  # made due by each round
        for person in people:
            actor = await actor_for(session, AuthContext(user=person.user))
            connector = await purposes.create_personal(
                session,
                actor,
                purpose=purposes.Purpose.CALENDAR,
                kind=AuthKind.HEADER,
                origin=origin,
                header_name="Authorization",
                secret=SecretStr(BASIC),
            )
            account = CalendarAccount(
                org_id=org_id,
                user_id=person.user.id,
                provider=Provider.CALDAV,
                connector_id=connector.id,
                origins=[origin],
                next_sync_at=later,
                version=1,
            )
            calendar = await calendar_of(
                session, org_id, person.space_id, kind=CalendarKind.EXTERNAL, name="Extern"
            )
            session.add(account)
            await session.flush()
            session.add(
                CalendarLink(
                    org_id=org_id,
                    account_id=account.id,
                    calendar_id=calendar.id,
                    space_id=person.space_id,
                    remote_id=origin + WORK,
                    mode=LinkMode.TWO_WAY,
                    version=1,
                )
            )
    return org_id


async def _state(
    database: Database, org_id: uuid.UUID, since: datetime
) -> tuple[int, int, int, list[datetime], list[datetime]]:
    """Accounts synced (due again a while after `since`) and failed, event rows, the
    claims of the leases held now and the finishes of the accounts synced."""
    async with database.session_factory() as session:
        rows = (
            await session.execute(
                select(
                    CalendarAccount.next_sync_at,
                    CalendarAccount.state,
                    CalendarAccount.failures,
                    CalendarAccount.leased_until,
                ).where(CalendarAccount.org_id == org_id)
            )
        ).all()
        events = await session.scalar(
            select(func.count())
            .select_from(CalendarEvent)
            .where(CalendarEvent.org_id == org_id, CalendarEvent.deleted_at.is_(None))
        )
    failed = sum(1 for _, state, failures, _ in rows if failures or state != AccountState.ACTIVE)
    finishes = [
        due - INTERVAL
        for due, state, failures, _ in rows
        if not failures and state == AccountState.ACTIVE and due > since + SYNCED_FOR
    ]
    claims = [until - LEASE for *_, until in rows if until is not None]
    return len(finishes), failed, int(events or 0), claims, finishes


async def _round(
    database: Database, org_id: uuid.UUID, name: str, accounts: int, sampler: Sampler, pid: int
) -> dict[str, Any]:
    mark, rss_start = sampler.mark(), rss_kib(pid)
    async with database.session_factory() as session, session.begin():
        since = await session.scalar(select(func.now()))
        await session.execute(
            update(CalendarAccount)
            .where(CalendarAccount.org_id == org_id)
            .values(next_sync_at=func.now())
        )
    assert since is not None
    loop = asyncio.get_running_loop()
    started = loop.time()
    synced = failed = events = 0
    claims: list[datetime] = []
    finishes: list[datetime] = []
    while loop.time() - started < WAIT_SECONDS:
        synced, failed, events, held, finishes = await _state(database, org_id, since)
        claims += held
        if synced + failed >= accounts:
            break
        await asyncio.sleep(POLL if claims else CLAIM_POLL)
    waited, seconds = span_of(since, claims, finishes or [since])
    sampled = sampler.window(mark)
    print(f"{name}: {synced} synced, {failed} failed in {seconds:.1f} s", flush=True)
    return {
        "name": name,
        "accounts": accounts,
        "synced": synced,
        "failed": failed,
        "waited_s": waited,
        "seconds": seconds,
        "events": events,
        "connections": sampled.connections,
        "rss_start_kib": rss_start,
        "rss_max_kib": sampled.rss_max.get(pid, 0),
        "children_max_kib": sampled.children_max.get(pid, 0),
    }


async def measure(args: argparse.Namespace) -> dict[str, Any]:
    os.environ["HERD_SECRET_KEY"] = SECRET_KEY
    get_settings().secret_key = SecretStr(SECRET_KEY)  # the connectors' `enc:` secrets
    database = Database(args.database_url)
    await migrated(database)
    logs = Path(tempfile.mkdtemp(prefix="measure-sync-"))
    port = args.port + STUB_OFFSET
    stub, cert = await start_stub(port, logs)
    worker = None
    try:
        today = datetime.now(UTC).replace(hour=0, minute=0, second=0, microsecond=0)
        bodies = stub_events(args.events, today + timedelta(days=1))
        await put(port, cert, bodies)
        org_id = await _seed(database, args.accounts, f"https://localhost:{port}")
        context = await context_of(database, args.head)
        extra = {
            "HERD_DATA_DIR": str(logs),
            "HERD_CALENDAR_ALLOWED_HOSTS": "localhost",
            "HERD_CALENDAR_SYNC_MINUTES": str(SYNC_MINUTES),
            "SSL_CERT_FILE": str(cert),
        }
        worker = start_worker(args.database_url, args.port, logs, extra)
        await ready(worker)
        sampler = Sampler(args.database_url, [worker.pid]).start()
        rounds = [await _round(database, org_id, "first", args.accounts, sampler, worker.pid)]
        rounds.append(await _round(database, org_id, "again", args.accounts, sampler, worker.pid))
        changed = dict(list(bodies.items())[:CHANGED])
        await put(
            port, cert, {k: v.replace(b"SUMMARY:", b"SUMMARY:Neu ") for k, v in changed.items()}
        )
        rounds.append(await _round(database, org_id, "changed", args.accounts, sampler, worker.pid))
        await sampler.stop()
        async with database.session_factory() as session, session.begin():
            await session.execute(
                update(CalendarAccount)
                .where(CalendarAccount.org_id == org_id)
                .values(state=AccountState.PAUSED)
            )
    finally:
        if worker is not None:
            stop(worker)
        stub.terminate()
        stub.wait(timeout=10)
    await database.dispose()
    shutil.rmtree(logs, ignore_errors=True)  # the stub's certificate and the logs
    context["load_average_after"] = round(os.getloadavg()[0], 2)
    context["stub_events"] = args.events + 1  # the stub's own „Planung“ too
    return {"context": context, "rounds": rounds}
