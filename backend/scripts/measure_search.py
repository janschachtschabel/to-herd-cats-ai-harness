"""The search's measurement (plan M5 rest, task 12): full text alone against words and
meaning together, through `SearchService` as the route calls it, and how many of the
truly nearest chunks the way the code chooses finds.

    export HERD_MEASURE_DATABASE_URL=postgresql+asyncpg://herd:…@localhost:5433/herd_measure_x
    uv run python -m scripts.measure_search --out run.json [--calls 240]

The database is the measurement's own (its name holds `measure`, or `--own-database`);
it is migrated and, on its first run, filled with the made-up stock of
`search_stock.py` (some minutes, most of it the HNSW index); a run then takes about a
minute. No model runs: the query's vector is made up like the stock's, so the time to
turn a query into its vector is not in these numbers (the workflow „Models“ prints it,
`embedding_eval/query_times.py`). Each query runs both ways in turn, so a busy machine
slows both. Targets and verdict: `measure_search_report.py`; exit 1 on a miss."""

import argparse
import asyncio
import json
import os
import sys
import time
import uuid
from collections import Counter
from pathlib import Path
from typing import Any
from unittest.mock import patch

from sqlalchemy import func, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.actor import Actor
from app.core.db import Database
from app.core.pagination import PageParams
from app.core.principal import Principal, SystemRole
from app.modules.search import near, near_metrics
from app.modules.search.chunk_models import SearchChunk
from app.modules.search.hybrid_repository import Chunk, HybridRepository, spread
from app.modules.search.kinds import kinds
from app.modules.search.service import SearchService
from scripts import search_stock
from scripts.measure_calendar_app import database_url, migrated
from scripts.measure_search_report import misses, render

BEST = 20
RECALL_QUERIES = 40


async def stock_in(database: Database) -> search_stock.Stock:
    await migrated(database)
    async with database.session_factory() as session:
        found = await search_stock.find(session)
        if found is None:
            found = await search_stock.seed(session)
            await session.commit()
        await search_stock.analysed(session)
        await session.commit()
    return found


async def _timed(session: AsyncSession, actor: Actor, q: str, vector: near.Near | None) -> float:
    async def prepared(*_: Any, **__: Any) -> near.Near | None:
        return vector

    service = SearchService(session, between=session.commit)
    with patch.object(near, "prepare", prepared):  # no model here
        began = time.perf_counter()
        await service.search(actor, q, params=PageParams(limit=BEST))
        took = (time.perf_counter() - began) * 1000
    await session.commit()
    return took


def _found(truth: list[Chunk], found: list[Chunk]) -> float:
    best = {(c.source_id, c.ordinal) for c in truth[:BEST]}
    return len(best & {(c.source_id, c.ordinal) for c in found[:BEST]}) / max(1, len(best))


async def _recall(
    session: AsyncSession, actor: Actor, index_id: uuid.UUID, queries: list[tuple[str, list[float]]]
) -> tuple[int, list[float], list[float]]:
    """How many chunks she sees; the recall of the way chosen, and of the index alone."""
    (pages,) = kinds(session, actor, "x", ("page",))
    assert pages.seen is not None
    repository = HybridRepository(session, actor.org_id, index_id)
    every = repository._joined("page", pages.seen.cte("seen")).subquery()
    visible = await session.scalar(select(func.count()).select_from(every)) or 0
    chosen, alone = [], []
    for _, vector in queries:
        truth = await repository._rows(repository.exact("page", pages.seen, vector))
        chosen.append(_found(truth, (await repository.nearest("page", pages.seen, vector)).chunks))
        await repository._tune()
        by_index = repository.by_index("page", pages.seen, vector)
        alone.append(_found(truth, spread(await repository._rows(by_index))))
        await session.commit()
    return visible, chosen, alone


async def _plans(
    session: AsyncSession, actor: Actor, index_id: uuid.UUID, vector: list[float]
) -> dict[str, bool]:
    """Whether the HNSW index is in the plan of each way, as the planner chooses."""
    (pages,) = kinds(session, actor, "x", ("page",))
    assert pages.seen is not None
    repository = HybridRepository(session, actor.org_id, index_id)
    await repository._tune()
    ways = {"exact": repository.exact, "hnsw": repository.by_index}
    found = {
        name: "ix_search_chunk_embedding"
        in await search_stock.plan_of(session, way("page", pages.seen, vector))
        for name, way in ways.items()
    }
    await session.commit()
    return found


async def person_run(
    database: Database, stock: search_stock.Stock, name: str, calls: int
) -> dict[str, Any]:
    texts = search_stock.Texts()
    texts.rng.seed(f"queries {name}")
    ways: Counter[str] = Counter()
    person = Principal.user(stock.people[name])
    actor = Actor(stock.org_id, person, SystemRole.MEMBER, frozenset())
    noting = patch.object(near_metrics, "nearest", lambda way: ways.update([way]))
    async with database.session_factory() as session:
        queries = [texts.query() for _ in range(RECALL_QUERIES)]
        for q, vector in queries[:5]:  # warm: plans, caches
            await _timed(session, actor, q, None)
            await _timed(session, actor, q, near.Near(stock.index_id, vector))
        words, both = [], []
        with noting:
            for n in range(calls):
                q, vector = queries[n % len(queries)]
                words.append(await _timed(session, actor, q, None))
                both.append(await _timed(session, actor, q, near.Near(stock.index_id, vector)))
        visible, chosen, alone = await _recall(session, actor, stock.index_id, queries)
        plans = await _plans(session, actor, stock.index_id, queries[0][1])
        total = await session.scalar(
            select(func.count()).select_from(SearchChunk).where(SearchChunk.org_id == stock.org_id)
        )
    return {
        "visible": visible,
        "share": visible / (total or 1),
        "ways": dict(ways),
        "index_leads": plans,
        "words_ms": words,
        "hybrid_ms": both,
        "recall_at_20": chosen,
        "index_only_recall_at_20": alone,
    }


async def run(url: str, calls: int) -> dict[str, Any]:
    database = Database(url)
    try:
        stock = await stock_in(database)
        async with database.session_factory() as session:
            version = await session.scalar(
                text("SELECT extversion FROM pg_extension WHERE extname = 'vector'")
            )
        people = {
            name: await person_run(database, stock, name, calls) for name in search_stock.PEOPLE
        }
    finally:
        await database.dispose()
    load = round(os.getloadavg()[0], 2)
    return {"pgvector": version, "cpus": os.cpu_count(), "load_after": load, "people": people}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", required=True)
    parser.add_argument("--calls", type=int, default=240)
    parser.add_argument("--own-database", action="store_true")
    args = parser.parse_args()
    url = database_url(os.environ, own_database=args.own_database)
    found = asyncio.run(run(url, args.calls))
    Path(args.out).write_text(json.dumps(found, indent=1))
    print(render(found))
    for miss in (missed := misses(found)):
        print("missed:", miss)
    return 1 if missed else 0


if __name__ == "__main__":
    sys.exit(main())
