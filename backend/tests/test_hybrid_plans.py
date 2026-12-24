"""How the nearest chunks are looked up (plan M5 rest, task 12; the ruled
recommendation): a person who sees little is answered by the rights first, never by the
HNSW index, which would hand her a few of its own nearest; beyond `EXACT_MAX` chunks the
index leads and the exact way stands in for it when too few are left. On the made-up
stock of `scripts/search_stock.py`, small; at full size: `scripts/measure_search.py`."""

import uuid
from collections.abc import Sequence
from typing import Any

import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.actor import Actor
from app.core.principal import Principal, SystemRole
from app.modules.search import hybrid_repository
from app.modules.search.hybrid_repository import Chunk, HybridRepository, Seen, parsed
from app.modules.search.kinds import kinds
from scripts import search_stock

INDEX = "ix_search_chunk_embedding"
PAGES = 500


def _seen(session: AsyncSession, stock: search_stock.Stock, name: str) -> Seen:
    person = Principal.user(stock.people[name])
    actor = Actor(stock.org_id, person, SystemRole.MEMBER, frozenset())
    (pages,) = kinds(session, actor, "x", ("page",))
    assert pages.seen is not None
    return pages.seen


def _share(truth: Sequence[Chunk], found: Sequence[Chunk]) -> float:
    best = {(c.source_id, c.ordinal) for c in truth[:20]}
    return len(best & {(c.source_id, c.ordinal) for c in found[:20]}) / len(best)


async def test_the_way_follows_what_a_person_sees(
    session: AsyncSession, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(hybrid_repository, "EXACT_MAX", 500)
    stock = await search_stock.seed(session, pages=PAGES, exact_max=500)
    await search_stock.analysed(session)
    repository = HybridRepository(session, stock.org_id, stock.index_id)
    texts = search_stock.Texts()
    vectors = [texts.query()[1] for _ in range(8)]
    few, every = _seen(session, stock, "few"), _seen(session, stock, "all")

    # the plans, whatever the size of the tables says: neither may turn to the other's way
    for switch in ("enable_sort", "enable_seqscan"):
        await session.execute(text(f"SET LOCAL {switch} = off"))
    assert INDEX not in await search_stock.plan_of(
        session, repository.exact("page", few, vectors[0])
    )
    assert INDEX not in await search_stock.plan_of(
        session, repository.exact("page", every, vectors[0])
    )
    assert INDEX in await search_stock.plan_of(
        session, repository.by_index("page", every, vectors[0])
    )

    # few: every one of the best 20, by the exact way
    shares = []
    for vector in vectors:
        truth = await repository._rows(repository.exact("page", few, vector))
        found = await repository.nearest("page", few, vector)
        assert found.way == "exact"
        shares.append(_share(truth, found.chunks))
    assert min(shares) == 1.0

    # beyond the bound the index leads, 200 of them, nearest first
    for vector in vectors:
        truth = await repository._rows(repository.exact("page", every, vector))
        found = await repository.nearest("page", every, vector)
        assert found.way == "hnsw" and len(found.chunks) == 200
        assert [c.distance for c in found.chunks] == sorted(c.distance for c in found.chunks)
        assert _share(truth, found.chunks) >= 0.9

    # too few of the index's neighbours may be seen: the exact way, complete
    monkeypatch.setattr(hybrid_repository, "EXACT_MAX", 10)
    monkeypatch.setattr(hybrid_repository, "EF_SEARCH", 50)
    monkeypatch.setattr(hybrid_repository, "MAX_SCAN_TUPLES", 50)
    truth = await repository._rows(repository.exact("page", few, vectors[0]))
    found = await repository.nearest("page", few, vectors[0])
    assert found.way == "hnsw_exact" and found.chunks == truth

    # more to see than the exact way may compute: what the index gave (review RA12-7)
    monkeypatch.setattr(hybrid_repository, "EXACT_LIMIT", 11)
    found = await repository.nearest("page", few, vectors[0])
    assert found.way == "hnsw_short" and len(found.chunks) < 200
    assert {c.source_id for c in found.chunks} <= {c.source_id for c in truth}


@pytest.mark.parametrize(
    ("version", "iterative"),
    [("0.6.0", False), ("0.7.4", False), ("0.8.0", True), ("0.10.1", True)],
)
async def test_the_iterative_scan_is_asked_for_where_it_exists(
    session: AsyncSession, monkeypatch: pytest.MonkeyPatch, version: str, iterative: bool
) -> None:
    """Older versions refuse the names (`hnsw.` is theirs), so they are never set there."""
    monkeypatch.setitem(hybrid_repository._versions, "vector", parsed(version))
    stock_org = uuid.uuid4()
    repository = HybridRepository(session, stock_org, stock_org)
    sent: list[str] = []

    async def noted(stmt: Any) -> None:
        sent.extend(str(v) for v in stmt.compile().params.values())

    monkeypatch.setattr(session, "execute", noted)
    await repository._tune()
    assert "hnsw.ef_search" in sent and "1000" in sent
    assert {"enable_sort", "jit"} <= set(sent)
    assert ("hnsw.iterative_scan" in sent) is iterative


async def test_the_planner_is_left_as_it_was(session: AsyncSession) -> None:
    """Sorting is off for the index's statement alone; the rest of the transaction plans
    as ever, whatever it was set to."""
    stock = await search_stock.seed(session, pages=20, exact_max=500)
    repository = HybridRepository(session, stock.org_id, stock.index_id)
    await session.execute(text("SET LOCAL jit = off"))
    during: list[str] = []
    rows = repository._rows

    async def noted(stmt: Any) -> list[Chunk]:
        during.append(str(await session.scalar(text("SHOW enable_sort"))))
        return await rows(stmt)

    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(repository, "_rows", noted)
        patch.setattr(hybrid_repository, "EXACT_MAX", 1)
        found = await repository.nearest(
            "page", _seen(session, stock, "all"), search_stock.Texts().query()[1]
        )
    assert found.way == "hnsw_exact" and during == ["off", "on"]
    assert await session.scalar(text("SHOW enable_sort")) == "on"
    assert await session.scalar(text("SHOW jit")) == "off"
