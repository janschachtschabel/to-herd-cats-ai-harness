"""The calendar's measurements (plan M10 Tasks 3c and 23), each as processes against a
database of its own. `window`: the expansion through `window.list_window` and the real
route (the public app in this process, over ASGI), „Meine Termine“, series whose count
per period varies, and the availability load shape (the events of 20 people's personal
calendars loaded in one statement and expanded by `expansion.effective`). The others
live in their own modules (`measure_calendar_<command>.py`): `freebusy` (the route for
3 and 20 people), `reminders` (1,000 due at once, worker processes), `sync` (rounds of
CalDAV accounts against the stub) and `import` (a 5,000-event `.ics`).

    uv run python -m scripts.measure_calendar window \
        --database-url postgresql+asyncpg://herd:herd@localhost:5433/herd_measure_x \
        --out run.json [--calls 200] [--extra-calls 50]
    uv run python -m scripts.measure_calendar freebusy|reminders|sync|import \
        --database-url URL --out run.json  (each command's --help names its options)

The database is migrated and, on its first run, filled (`measure_calendar_seed`);
later runs reuse the stock. Each case first warms up (10 calls, not recorded), then
records each call's duration, its SQL statements (counted on the engine) and, where the
path sees it, the expansion's counted work (`expansion.Budget`: rows × `ROW_WORK` +
rule candidates). Calls rotate over ten windows around the anchor (Monday 23 November
2026, in Europe/Berlin). `scripts/measure_calendar_report.py` judges the file.
"""

import argparse
import asyncio
import importlib
import json
import os
import subprocess
import time
from collections.abc import Awaitable, Callable, Coroutine
from dataclasses import asdict
from datetime import datetime
from pathlib import Path
from typing import Any

from httpx import AsyncClient
from sqlalchemy import event
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.access import actor_for
from app.core.actor import Actor
from app.core.db import Database, set_database
from app.core.errors import ValidationFailed
from app.core.heap import freeze_startup_heap
from app.core.pagination import PageParams
from app.modules.auth.context import AuthContext
from app.modules.calendars import expansion
from app.modules.calendars.window import list_window
from app.modules.users.models import User
from scripts import measure_calendar_seed as stock_of
from scripts.measure_calendar_app import Queries, context_of, signed_in, stock_in
from scripts.measure_calendar_report import Call
from scripts.measure_calendar_shapes import busy_times, month_grids, spans, weeks

WARM_UP = 10
TOO_DENSE = "calendar.window_too_dense"


type Measured = Callable[[int], Awaitable[Call]]


class Bench:
    def __init__(self, database: Database, queries: Queries) -> None:
        self.database, self.queries = database, queries

    async def record(self, measured: Measured, calls: int) -> list[dict[str, Any]]:
        for i in range(WARM_UP):
            await measured(i)
        return [asdict(await measured(i)) for i in range(calls)]

    async def timed(self, work: Callable[[AsyncSession], Awaitable[Call]]) -> Call:
        """One call of `work`, timed; a window or an expansion refused as too dense is
        a call answered 422 (as through the route), which the report counts."""
        before, started = self.queries.count, time.perf_counter()
        async with self.database.session_factory() as session:
            try:
                found = await work(session)
                await session.commit()
            except (ValidationFailed, expansion.TooDense) as refused:
                if isinstance(refused, ValidationFailed) and refused.code != TOO_DENSE:
                    raise
                await session.rollback()
                found = Call(ms=0, queries=0, status=422)
        ms = (time.perf_counter() - started) * 1000
        return Call(**{**asdict(found), "ms": ms, "queries": self.queries.count - before})

    def window(
        self,
        actor: Actor,
        windows: list[tuple[datetime, datetime]],
        *,
        every_page: bool,
        mine: bool = False,
    ) -> Measured:
        async def measured(i: int) -> Call:
            start, end = windows[i % len(windows)]

            async def work(session: AsyncSession) -> Call:
                rows = candidates = items = 0
                cursor = None
                while True:
                    budget = expansion.Budget()
                    page = await list_window(
                        session,
                        actor,
                        start=start,
                        end=end,
                        calendar_ids=None,
                        space_id=None,
                        mine=mine,
                        query=None,
                        params=PageParams(limit=100, cursor=cursor),
                        viewer_zone=stock_of.ZONE,
                        budget=budget,
                    )
                    rows, candidates = rows + budget.rows, candidates + budget.counter.candidates
                    items += len(page.items)
                    cursor = page.next_cursor
                    if cursor is None or not every_page:
                        break
                work = rows * expansion.ROW_WORK + candidates
                found = items if every_page else None
                return Call(
                    ms=0, queries=0, work=work, candidates=candidates, rows=rows, occurrences=found
                )

            return await self.timed(work)

        return measured

    def route(
        self, client: AsyncClient, windows: list[tuple[datetime, datetime]], *, mine: bool = False
    ) -> Measured:
        async def measured(i: int) -> Call:
            start, end = windows[i % len(windows)]
            params: dict[str, str | int] = {
                "from": start.isoformat(),
                "to": end.isoformat(),
                "limit": 100,
                "time_zone": stock_of.ZONE,
            }
            if mine:
                params["mine"] = "true"
            before, started = self.queries.count, time.perf_counter()
            r = await client.get("/api/calendar/events", params=params)
            ms = (time.perf_counter() - started) * 1000
            return Call(ms=ms, queries=self.queries.count - before, status=r.status_code)

        return measured

    def availability(self, org_id: Any, people: dict[Any, Any], days: int) -> Measured:
        windows = spans(days)

        async def measured(i: int) -> Call:
            start, end = windows[i % len(windows)]

            async def work(session: AsyncSession) -> Call:
                busy, spent = await busy_times(session, org_id, people, start, end)
                return Call(
                    ms=0,
                    queries=0,
                    work=sum(b.spent() for b in spent),
                    candidates=sum(b.counter.candidates for b in spent),
                    rows=sum(b.rows for b in spent),
                    occurrences=sum(len(v) for v in busy.values()),
                )

            return await self.timed(work)

        return measured


async def window(args: argparse.Namespace) -> dict[str, Any]:
    database = Database(args.database_url)
    set_database(database)  # the public app's sessions
    queries = Queries()
    event.listen(database.engine.sync_engine, "before_cursor_execute", queries.hit)
    stock = await stock_in(database)
    async with database.session_factory() as session:
        actors = {
            name: await actor_for(session, AuthContext(user=await session.get_one(User, user.id)))
            for name, user in (
                ("viewer", stock.viewer),
                ("idle", stock.idle_viewer),
                ("bound", stock.bound_viewer),
                ("varying", stock.varying_viewer),
            )
        }
    context = await context_of(database, args.head)
    bench, calls, extra = Bench(database, queries), args.calls, args.extra_calls
    client = await signed_in(database, stock.viewer)
    freeze_startup_heap()  # as `app.launch` does once its apps exist
    cases: dict[str, list[dict[str, Any]]] = {}
    plan: list[tuple[str, Measured, int]] = [
        ("week", bench.window(actors["viewer"], weeks(), every_page=False), calls),
        ("week_route", bench.route(client, weeks()), calls),
        ("week_all_pages", bench.window(actors["viewer"], weeks(), every_page=True), calls),
        ("week_mine", bench.window(actors["viewer"], weeks(), every_page=False, mine=True), calls),
        ("week_mine_route", bench.route(client, weeks(), mine=True), calls),
        (
            "week_mine_all_pages",
            bench.window(actors["viewer"], weeks(), every_page=True, mine=True),
            calls,
        ),
        ("week_varying", bench.window(actors["varying"], weeks(), every_page=False), calls),
        (
            "week_varying_all_pages",
            bench.window(actors["varying"], weeks(), every_page=True),
            calls,
        ),
        ("month", bench.window(actors["viewer"], month_grids(), every_page=False), calls),
        ("month_route", bench.route(client, month_grids()), calls),
        ("month_all_pages", bench.window(actors["viewer"], month_grids(), every_page=True), extra),
        ("month_varying", bench.window(actors["varying"], month_grids(), every_page=False), calls),
        ("availability_14", bench.availability(stock.org_id, stock.people, 14), calls),
        ("availability_62", bench.availability(stock.org_id, stock.people, 62), calls),
        ("idle_4001", bench.window(actors["idle"], weeks(), every_page=False), extra),
        ("bound", bench.window(actors["bound"], weeks(), every_page=False), extra),
    ]
    for name, measured, count in plan:
        if args.only and name not in args.only:
            continue
        cases[name] = await bench.record(measured, count)
        print(f"{name}: {len(cases[name])} calls", flush=True)
    await client.aclose()
    context["load_average_after"] = round(os.getloadavg()[0], 2)
    await database.dispose()
    return {"context": context, "cases": cases}


type Command = Callable[[argparse.Namespace], Coroutine[Any, Any, dict[str, Any]]]


def _command(name: str) -> Command:
    """The subcommand's `measure` (each in a module of its own, loaded when asked)."""
    if name == "window":
        return window
    module = importlib.import_module(f"scripts.measure_calendar_{name}")
    found: Command = module.measure
    return found


HELP = {
    "window": "measure the window, the route and availability (Task 3c, with „Meine Termine“)",
    "freebusy": "free/busy over the real route for 3 and for 20 people over 14 days",
    "reminders": "1,000 reminders due at once, fired by worker processes",
    "sync": "sync rounds of linked CalDAV accounts against the stub, by a worker process",
    "import": "importing a .ics of 5,000 events over the real route",
}


def main() -> None:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    sub = parser.add_subparsers(dest="command", required=True)
    for name, text in HELP.items():
        run = sub.add_parser(name, help=text)
        run.add_argument(
            "--database-url", required=True, help="a database of its own, never a shared one"
        )
        run.add_argument("--out", required=True)
        run.add_argument("--calls", type=int, default=200)
        if name == "window":
            run.add_argument("--extra-calls", type=int, default=50)
            run.add_argument("--only", nargs="*", help="measure only these cases")
        if name == "reminders":
            run.add_argument("--workers", type=int, default=3)
            run.add_argument("--reminders", type=int, default=1000)
        if name in ("reminders", "sync"):
            run.add_argument("--port", type=int, default=22300, help="first port of the processes")
        if name == "sync":
            run.add_argument("--accounts", type=int, default=200)
            run.add_argument("--events", type=int, default=50, help="in the stub's calendar")
        if name == "import":
            run.add_argument("--events", type=int, default=5000)
    args = parser.parse_args()
    head = subprocess.run(
        ["git", "rev-parse", "--short", "HEAD"],  # noqa: S607 - git from PATH, as a developer runs it
        capture_output=True,
        text=True,
        check=False,
    )
    args.head = head.stdout.strip()
    measured = asyncio.run(_command(args.command)(args))
    Path(args.out).write_text(json.dumps({"command": args.command, **measured}, indent=1))


if __name__ == "__main__":
    main()
