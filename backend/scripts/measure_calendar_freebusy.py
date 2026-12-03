"""Free/busy over the real route (plan M10 Task 23): `POST /api/calendar/freebusy` of
the public app in this process (over ASGI, signed in as the window's viewer), for 3 and
for 20 of the stock's people over 14 days, rotating over the availability spans of Task
3c. Each person is busy by her personal calendar, the team events she organises (the
stock's organisers are its 20 people) and those she is invited to and did not decline
(decision 4), so this is the load of Task 3c's availability shape and more.

The route counts 60 queries per asker in 10 minutes (429 `calendar.freebusy_limited`);
before each call the viewer's own hits are deleted, outside the timing, so every call
meets the limiter as a person's first queries do (a count over at most a few rows) and
none is refused. Calls and their statements are recorded like the window's
(`measure_calendar_report.Call`).

    HERD_MEASURE_DATABASE_URL=… uv run python -m scripts.measure_calendar freebusy \
        --out run.json
"""

import argparse
import os
import time
import uuid
from collections.abc import Sequence
from dataclasses import asdict
from datetime import datetime
from typing import Any

from httpx import AsyncClient
from sqlalchemy import delete, event

from app.core.db import Database, set_database
from app.core.heap import freeze_startup_heap
from app.core.principal import Principal
from app.core.ratelimit import LONG, RateLimitHit
from scripts.measure_calendar_app import Queries, context_of, signed_in, stock_in
from scripts.measure_calendar_report import Call
from scripts.measure_calendar_shapes import spans

WARM_UP = 10
DAYS = 14
PEOPLE = (3, 20)


async def _forget_hits(database: Database, asker: uuid.UUID) -> None:
    """The asker's free/busy hits, no one else's (review R23-8)."""
    async with database.session_factory() as session:
        key = f"{LONG}freebusy:{Principal.user(asker)}"
        await session.execute(delete(RateLimitHit).where(RateLimitHit.key == key))
        await session.commit()


async def _call(
    database: Database,
    queries: Queries,
    client: AsyncClient,
    asker: uuid.UUID,
    people: Sequence[uuid.UUID],
    window: tuple[datetime, datetime],
) -> Call:
    await _forget_hits(database, asker)
    body = {
        "people": [str(p) for p in people],
        "start": window[0].isoformat(),
        "end": window[1].isoformat(),
    }
    before, started = queries.count, time.perf_counter()
    r = await client.post("/api/calendar/freebusy", json=body)
    ms = (time.perf_counter() - started) * 1000
    found = r.json().get("people", []) if r.status_code == 200 else []
    spans_found = sum(len(p["busy"]) for p in found)
    return Call(
        ms=ms,
        queries=queries.count - before,
        status=r.status_code,
        occurrences=spans_found if r.status_code == 200 else None,
    )


async def measure(args: argparse.Namespace) -> dict[str, Any]:
    database = Database(args.database_url)
    set_database(database)  # the public app's sessions
    queries = Queries()
    event.listen(database.engine.sync_engine, "before_cursor_execute", queries.hit)
    stock = await stock_in(database)
    context = await context_of(database, args.head)
    client = await signed_in(database, stock.viewer)
    freeze_startup_heap()  # as `app.launch` does once its apps exist
    everyone, asker = sorted(stock.people.values()), stock.viewer.id
    windows = spans(DAYS)
    cases: dict[str, list[dict[str, Any]]] = {}
    for size in PEOPLE:
        people = everyone[:size]
        for i in range(WARM_UP):
            await _call(database, queries, client, asker, people, windows[i % len(windows)])
        cases[f"freebusy_{size}_{DAYS}"] = [
            asdict(await _call(database, queries, client, asker, people, windows[i % len(windows)]))
            for i in range(args.calls)
        ]
        print(f"freebusy_{size}_{DAYS}: {args.calls} calls", flush=True)
    await client.aclose()
    context["load_average_after"] = round(os.getloadavg()[0], 2)
    await database.dispose()
    return {"context": context, "cases": cases}
