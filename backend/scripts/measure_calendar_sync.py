"""Sync rounds of linked CalDAV accounts against the stub (plan M10 Task 23, decision 13).

    uv run python -m scripts.measure_calendar sync --database-url URL --out run.json \
        [--accounts 200] [--events 50] [--port 22300]

The CalDAV stub of the tests runs as a process of its own (`tests.support.
caldav_stub_process`, https on `--port` + 50 for `localhost`, a certificate made for the
run) and its calendar „Arbeit“ is given `--events` events over CalDAV (`stub_events`:
four in five single events in the coming three months, one in five weekly series of
ten). An organisation of its own: `--accounts` people, each with a CalDAV access (a
header connector of purpose `calendar`, the stub's Basic access, stored `enc:`), an
account and one `two_way` link of an `external` calendar in her personal space to the
stub's calendar, the sync switch on. One worker process (`HERD_ROLE=worker`, internal
port `--port`) syncs them as production does (`CalendarSync`: `SYNC_AT_ONCE` accounts at
a time, each a round of its own).

Three rounds, each by making every account due at once and waiting until each has
synced (due again in `HERD_CALENDAR_SYNC_MINUTES`, set to a day) or failed:
- `first`: the first read of each link (every event of the stub mirrored);
- `again`: nothing changed (the sync token answers nothing new);
- `changed`: `CHANGED` events changed at the stub first (each account reads them).
Recorded per round: the accounts synced and failed, the duration (from due to the last
account done, polled every 0.25 s), the event rows in the linked calendars after it, the
worker's database connections and its resident memory (at the round's start, at most).
Earlier runs' accounts in the database are paused first. Mirror copies (Task 16) are
not part of it: no account names a copy link.
"""

import argparse
import asyncio
import os
import ssl
import subprocess
import sys
import tempfile
import uuid
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import httpx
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
from scripts.measure_calendar_app import context_of, migrated
from scripts.measure_calendar_people import calendar_of, organisation
from scripts.measure_calendar_procs import (
    BACKEND,
    SECRET_KEY,
    Sampler,
    ready,
    rss_kib,
    start_worker,
    stop,
)

STUB_OFFSET = 50
BASIC = "dXNlcjphcHAtcGFzc3dvcmQ="  # base64("user:app-password"), the stub's access
WORK = "/dav/calendars/anna/work/"
CHANGED = 5
WAIT_SECONDS = 900.0
SYNCED_FOR = timedelta(hours=1)  # due later than this after the round: it synced


def stub_events(count: int, start: datetime) -> dict[str, bytes]:
    """The stub's events by file name: the same for the same count and start."""
    out = {}
    for n in range(count):
        at = start + timedelta(days=(n * 7) % 90, hours=8 + n % 9)
        end = at + timedelta(hours=1)
        rule = ["RRULE:FREQ=WEEKLY;COUNT=10"] if n % 5 == 0 else []
        lines = [
            "BEGIN:VCALENDAR",
            "VERSION:2.0",
            "PRODID:-//herd//Messung M10 Task 23//DE",
            "BEGIN:VEVENT",
            f"UID:sync-{n:04d}@messung.example",
            f"DTSTAMP:{start:%Y%m%dT%H%M%S}Z",
            f"DTSTART:{at:%Y%m%dT%H%M%S}Z",
            f"DTEND:{end:%Y%m%dT%H%M%S}Z",
            f"SUMMARY:Termin {n}",
            *rule,
            "END:VEVENT",
            "END:VCALENDAR",
            "",
        ]
        out[f"sync-{n:04d}.ics"] = "\r\n".join(lines).encode()
    return out


def _certificate(directory: Path) -> tuple[Path, Path]:
    script = (
        "import sys; from pathlib import Path;"
        " from tests.support.openai_stub import self_signed;"
        " self_signed(Path(sys.argv[1]), ['localhost'])"
    )
    subprocess.run([sys.executable, "-c", script, str(directory)], cwd=BACKEND, check=True)  # noqa: S603 - this interpreter, fixed arguments
    return directory / "stub-cert.pem", directory / "stub-key.pem"


def _spawn_stub(port: int, logs: Path, cert: Path, key: Path) -> subprocess.Popen[bytes]:
    with (logs / "stub.log").open("wb") as sink:
        process = subprocess.Popen(  # noqa: S603 - this interpreter, fixed arguments
            [
                sys.executable,
                "-m",
                "tests.support.caldav_stub_process",
                *("--port", str(port), "--certfile", str(cert), "--keyfile", str(key)),
            ],
            cwd=BACKEND,
            stdout=sink,
            stderr=subprocess.STDOUT,
        )
    return process


async def _stub(port: int, logs: Path) -> tuple[subprocess.Popen[bytes], Path]:
    cert, key = _certificate(logs)
    process = _spawn_stub(port, logs, cert, key)
    context = ssl.create_default_context(cafile=str(cert))
    async with httpx.AsyncClient(verify=context, trust_env=False) as client:
        for _ in range(300):
            try:
                if (await client.get(f"https://localhost:{port}/_stub/log")).status_code == 200:
                    return process, cert
            except httpx.HTTPError:
                await asyncio.sleep(0.1)
    raise SystemExit("the CalDAV stub did not start")


async def _put(port: int, cert: Path, bodies: dict[str, bytes]) -> None:
    context = ssl.create_default_context(cafile=str(cert))
    headers = {"Authorization": f"Basic {BASIC}", "Content-Type": "text/calendar"}
    async with httpx.AsyncClient(verify=context, trust_env=False, headers=headers) as client:
        for name, body in bodies.items():
            r = await client.put(f"https://localhost:{port}{WORK}{name}", content=body)
            r.raise_for_status()


async def _seed(database: Database, accounts: int, origin: str) -> uuid.UUID:
    async with database.session_factory() as session, session.begin():
        await session.execute(update(CalendarAccount).values(state=AccountState.PAUSED))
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


async def _state(database: Database, org_id: uuid.UUID, since: datetime) -> tuple[int, int, int]:
    """Accounts synced (due again a while after `since`), failed, and event rows."""
    async with database.session_factory() as session:
        rows = (
            await session.execute(
                select(
                    CalendarAccount.next_sync_at, CalendarAccount.state, CalendarAccount.failures
                ).where(CalendarAccount.org_id == org_id)
            )
        ).all()
        events = await session.scalar(
            select(func.count())
            .select_from(CalendarEvent)
            .where(CalendarEvent.org_id == org_id, CalendarEvent.deleted_at.is_(None))
        )
    failed = sum(1 for _, state, failures in rows if failures or state != AccountState.ACTIVE)
    synced = sum(
        1
        for due, state, failures in rows
        if not failures and state == AccountState.ACTIVE and due > since + SYNCED_FOR
    )
    return synced, failed, int(events or 0)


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
    while loop.time() - started < WAIT_SECONDS:
        synced, failed, events = await _state(database, org_id, since)
        if synced + failed >= accounts:
            break
        await asyncio.sleep(0.25)
    seconds = loop.time() - started
    sampled = sampler.window(mark)
    print(f"{name}: {synced} synced, {failed} failed in {seconds:.1f} s", flush=True)
    return {
        "name": name,
        "accounts": accounts,
        "synced": synced,
        "failed": failed,
        "seconds": seconds,
        "events": events,
        "connections": sampled.connections,
        "rss_start_kib": rss_start,
        "rss_max_kib": sampled.rss_max.get(pid, 0),
    }


async def measure(args: argparse.Namespace) -> dict[str, Any]:
    os.environ["HERD_SECRET_KEY"] = SECRET_KEY
    get_settings().secret_key = SecretStr(SECRET_KEY)  # the connectors' `enc:` secrets
    database = Database(args.database_url)
    await migrated(database)
    logs = Path(tempfile.mkdtemp(prefix="measure-sync-"))
    port = args.port + STUB_OFFSET
    stub, cert = await _stub(port, logs)
    worker = None
    try:
        today = datetime.now(UTC).replace(hour=0, minute=0, second=0, microsecond=0)
        bodies = stub_events(args.events, today + timedelta(days=1))
        await _put(port, cert, bodies)
        org_id = await _seed(database, args.accounts, f"https://localhost:{port}")
        context = await context_of(database, args.head)
        extra = {
            "HERD_DATA_DIR": str(logs),
            "HERD_CALENDAR_ALLOWED_HOSTS": "localhost",
            "HERD_CALENDAR_SYNC_MINUTES": "1440",
            "SSL_CERT_FILE": str(cert),
        }
        worker = start_worker(args.database_url, args.port, logs, extra)
        await ready(worker)
        sampler = Sampler(args.database_url, [worker.pid]).start()
        rounds = [await _round(database, org_id, "first", args.accounts, sampler, worker.pid)]
        rounds.append(await _round(database, org_id, "again", args.accounts, sampler, worker.pid))
        changed = dict(list(bodies.items())[:CHANGED])
        await _put(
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
    context["load_average_after"] = round(os.getloadavg()[0], 2)
    context["stub_events"] = args.events + 1  # the stub's own „Planung“ too
    return {"context": context, "rounds": rounds}
