"""What the calendar's measurements share (plan M10 Tasks 3c and 23): the migrated and
filled database (`stock_in`), a signed-in client of the public app in this process over
ASGI (`signed_in`), the run's context (`context_of`: load, machine, versions, head) and
the statement counter on the engine (`Queries`), and the database to write into
(`database_url`: from `HERD_MEASURE_DATABASE_URL`, never the command line, and only a
database whose name holds `measure` unless the person says it is her own, review R23-8:
a measurement pauses accounts, deletes rate-limit hits, sets a person's password and
starts workers that run every loop against it)."""

import logging
import os
import platform
import secrets
from collections.abc import Mapping
from datetime import datetime
from typing import Any

from httpx import ASGITransport, AsyncClient
from sqlalchemy import func, select, text, update
from sqlalchemy.engine import make_url

from app.core.db import Database
from app.core.migrations import upgrade_head
from app.core.security import hash_password
from app.modules.calendars.event_models import CalendarEvent
from app.modules.users.models import User
from app.web.public import create_public_app
from scripts import measure_calendar_seed as stock_of

URL_VARIABLE = "HERD_MEASURE_DATABASE_URL"
MARK = "measure"


def database_url(environ: Mapping[str, str], *, own_database: bool) -> str:
    """The measured database's URL from the environment; its name must hold `MARK`
    unless `own_database`."""
    url = environ.get(URL_VARIABLE, "")
    if not url:
        raise SystemExit(f"set {URL_VARIABLE} to a database of the measurement's own")
    name = make_url(url).database or ""
    if MARK not in name and not own_database:
        raise SystemExit(
            f"the database {name!r} is not named for a measurement (no {MARK!r} in it):"
            " give it one, or --own-database if it is yours alone"
        )
    return url


class Queries:
    """SQL statements sent through the engine."""

    def __init__(self) -> None:
        self.count = 0

    def hit(self, *_: Any) -> None:
        self.count += 1


async def migrated(database: Database) -> None:
    async with database.engine.begin() as connection:
        await connection.run_sync(upgrade_head)


async def stock_in(database: Database) -> stock_of.Stock:
    await migrated(database)
    async with database.session_factory() as session:
        found = await stock_of.find(session)
        if found is None:
            found = await stock_of.seed(session, hash_password(secrets.token_urlsafe(16)))
            await session.commit()
    return found


async def signed_in(database: Database, user: User) -> AsyncClient:
    """A signed-in client of the public app; the person's password is a new random one."""
    password = secrets.token_urlsafe(24)
    async with database.session_factory() as session:
        await session.execute(
            update(User).where(User.id == user.id).values(password_hash=hash_password(password))
        )
        await session.commit()
    transport = ASGITransport(app=create_public_app(), raise_app_exceptions=False)
    client = AsyncClient(
        transport=transport, base_url="http://measure", headers={"X-Requested-With": "herd"}
    )
    r = await client.post("/api/auth/login", json={"email": user.email, "password": password})
    if r.status_code != 200:
        raise SystemExit(f"login: {r.status_code}")
    logging.getLogger("app.request").setLevel(logging.WARNING)  # one line per call otherwise
    return client


async def context_of(database: Database, head: str) -> dict[str, Any]:
    async with database.session_factory() as session:
        version = await session.scalar(text("SHOW server_version"))
        events = await session.scalar(select(func.count()).select_from(CalendarEvent))
    return {
        "load_average_before": round(os.getloadavg()[0], 2),
        "cpus": os.cpu_count(),
        "python": platform.python_version(),
        "postgres": version,
        "events": events,
        "head": head,
        "started": datetime.now().astimezone().isoformat(timespec="seconds"),
    }
