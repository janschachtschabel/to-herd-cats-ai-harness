"""The query's vector (plan M5 rest decisions 14 and 17, task 12): made in this process
with no transaction open, by a model loaded in the background, within a fifth of a
second, else None and the search is full text; never a word of the query in a log."""

import asyncio
import logging
import threading
import time
import uuid
from collections.abc import AsyncIterator, Callable
from contextlib import asynccontextmanager
from pathlib import Path

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.metrics import REGISTRY
from app.core.models_base import utcnow
from app.modules.orgs.models import Organization
from app.modules.search import embedder, model, near
from app.modules.search.chunk_models import EmbeddingIndex, IndexState
from app.web import public
from tests.factories_near import indexing, model_dir, model_loaded, unit_of
from tests.real_db import RealDb
from tests.support.fake_embedder import FakeEmbedder, vector

__all__ = ["indexing", "model_dir", "model_loaded"]
SECRET = "Kuendigungsgrund Zebra"


@pytest.fixture
async def ready(session: AsyncSession, org: Organization) -> EmbeddingIndex:
    row = EmbeddingIndex(
        org_id=org.id, generation=1, model=model.NAME, state=IndexState.READY, created_at=utcnow()
    )
    session.add(row)
    await session.flush()
    return row


def _count(outcome: str) -> float:
    return REGISTRY.get_sample_value("herd_search_total", {"outcome": outcome}) or 0.0


async def _until(there: Callable[[], bool]) -> None:
    for _ in range(1000):
        if there():
            return
        await asyncio.sleep(0.01)
    raise AssertionError("it never came")


class Slow(FakeEmbedder):
    def __init__(self) -> None:
        super().__init__()
        self.go = threading.Event()

    def embed(self, texts: list[str], *, query: bool) -> list[list[float]]:
        self.go.wait(10)
        return super().embed(texts, query=query)


async def test_the_vector_comes_with_the_ready_generation(
    session: AsyncSession, ready: EmbeddingIndex, model_loaded: FakeEmbedder
) -> None:
    before = _count("hybrid")
    found = await near.prepare(unit_of(session), ready.org_id, " Urlaub  ")
    assert found == near.Near(ready.id, vector("Urlaub"))
    assert model_loaded.calls == [(1, True)]  # as a query, with the model's prefix
    assert _count("hybrid") == before + 1
    assert "0." not in repr(found)


async def test_no_transaction_is_open_while_the_model_works(
    session: AsyncSession, ready: EmbeddingIndex, model_loaded: FakeEmbedder
) -> None:
    open_units: list[int] = []
    inside = 0

    @asynccontextmanager
    async def units() -> AsyncIterator[AsyncSession]:
        nonlocal inside
        inside += 1
        yield session
        inside -= 1

    embed = model_loaded.embed

    def watched(texts: list[str], *, query: bool) -> list[list[float]]:
        open_units.append(inside)
        return embed(texts, query=query)

    model_loaded.embed = watched  # type: ignore[method-assign]
    assert await near.prepare(units, ready.org_id, "Urlaub") is not None
    assert open_units == [0]


async def test_without_a_model_nothing_is_asked(session: AsyncSession, org: Organization) -> None:
    def units() -> near.Unit:
        raise AssertionError("the database was asked")

    before = _count("no_model")
    assert await near.prepare(units, org.id, "Urlaub") is None
    assert _count("no_model") == before + 1


@pytest.mark.parametrize("q", ["HC-42", "42", '"Urlaub beantragen"', "Urlaub -Antrag", "", " "])
async def test_exact_input_stays_a_search_by_words(
    q: str, session: AsyncSession, ready: EmbeddingIndex, model_loaded: FakeEmbedder
) -> None:
    """A key, a quoted phrase and an excluded word say exactly what is wanted: texts
    of a like meaning would bring back what they exclude."""
    assert await near.prepare(unit_of(session), ready.org_id, q) is None
    assert model_loaded.calls == []


@pytest.mark.parametrize("q", ["E-Mail einrichten", "wie viele Tage - ungefähr", "3 Tage"])
async def test_a_hyphen_or_a_number_among_words_is_no_operator(
    q: str, session: AsyncSession, ready: EmbeddingIndex, model_loaded: FakeEmbedder
) -> None:
    assert await near.prepare(unit_of(session), ready.org_id, q) is not None


@pytest.mark.parametrize("change", [{"state": "building"}, {"state": "retired"}, {"model": "x@1"}])
async def test_only_a_ready_generation_of_this_model_serves(
    change: dict[str, str], session: AsyncSession, ready: EmbeddingIndex, model_loaded: FakeEmbedder
) -> None:
    for name, value in change.items():
        setattr(ready, name, value)
    await session.flush()
    before = _count("no_index")
    assert await near.prepare(unit_of(session), ready.org_id, "Urlaub") is None
    assert model_loaded.calls == [] and _count("no_index") == before + 1


async def test_the_model_loads_in_the_background_and_serves_the_next_search(
    session: AsyncSession,
    ready: EmbeddingIndex,
    model_dir: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    go, threads = threading.Event(), []

    def load(directory: Path, *, role: str) -> FakeEmbedder:
        threads.append(threading.current_thread())
        go.wait(10)
        return FakeEmbedder()

    monkeypatch.setattr(embedder, "load", load)
    before = _count("loading")
    for _ in range(3):  # nobody waits for it, and it is begun once
        assert await near.prepare(unit_of(session), ready.org_id, "Urlaub") is None
    assert _count("loading") == before + 3
    go.set()
    for _ in range(200):
        if embedder.at_hand(near.get_settings())[0] is not None:
            break
        await asyncio.sleep(0.01)
    assert await near.prepare(unit_of(session), ready.org_id, "Urlaub") is not None
    assert len(threads) == 1 and threads[0] is not threading.main_thread()
    embedder.forget()


async def test_a_directory_without_a_usable_model_is_no_model(
    session: AsyncSession, ready: EmbeddingIndex, model_dir: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setitem(embedder._LOADED, model_dir, (None, time.monotonic()))
    before = _count("no_model")
    assert await near.prepare(unit_of(session), ready.org_id, "Urlaub") is None
    assert _count("no_model") == before + 1


async def test_a_slow_model_is_not_waited_for_and_keeps_its_place(
    session: AsyncSession, ready: EmbeddingIndex, model_dir: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    slow = Slow()
    monkeypatch.setitem(embedder._LOADED, model_dir, (slow, 0.0))
    timeouts, busy = _count("timeout"), _count("busy")
    units = unit_of(session)
    for _ in range(near.SLOTS):
        assert await near.prepare(units, ready.org_id, "Urlaub", wait=0.02) is None
    assert _count("timeout") == timeouts + near.SLOTS
    # both threads still work: the next one waits for a place, no third thread begins
    assert await near.prepare(units, ready.org_id, "Urlaub", wait=0.02) is None
    assert slow.calls == []
    slow.go.set()
    assert await near.prepare(units, ready.org_id, "Urlaub", wait=10) is not None
    assert _count("busy") == busy + 1


async def test_a_first_search_waits_for_a_load_no_longer_than_for_a_vector(
    session: AsyncSession, ready: EmbeddingIndex, model_dir: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    go = threading.Event()

    def load(directory: Path, *, role: str) -> None:
        go.wait(10)

    monkeypatch.setattr(embedder, "_LOADED", {})
    monkeypatch.setattr(embedder, "load", load)
    before = _count("loading"), _count("no_model")
    assert await near.prepare(unit_of(session), ready.org_id, "Urlaub", wait=0.02) is None
    go.set()  # it ends without a model: said at once, not at the end of the wait
    found = await asyncio.wait_for(
        near.prepare(unit_of(session), ready.org_id, "Urlaub", wait=60), 10
    )
    assert found is None
    assert (_count("loading"), _count("no_model")) == (before[0] + 1, before[1] + 1)


@pytest.mark.parametrize("there", [True, False])
async def test_the_start_loads_the_model_only_where_it_serves(
    there: bool,
    session: AsyncSession,
    ready: EmbeddingIndex,
    model_dir: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """RA12-1: the API's start begins the load and does not wait for it."""
    if not there:
        ready.state = IndexState.RETIRED
        await session.flush()
    begun, go = threading.Event(), threading.Event()

    def load(directory: Path, *, role: str) -> FakeEmbedder:
        begun.set()
        go.wait(10)
        return FakeEmbedder()

    monkeypatch.setattr(embedder, "_LOADED", {})
    monkeypatch.setattr(embedder, "load", load)
    await near.warm(unit_of(session))
    assert await asyncio.to_thread(begun.wait, 5 if there else 0.1) is there
    go.set()
    if there:
        assert await near.prepare(unit_of(session), ready.org_id, "Urlaub", wait=10) is not None


@pytest.mark.parametrize("held", [False, True])
async def test_the_public_app_warms_it_beside_its_start(
    held: bool, real_db: RealDb, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The app serves while it loads; in maintenance the tables may be locked."""
    begun, ended = asyncio.Event(), asyncio.Event()

    async def warm(units: near.Units) -> None:
        begun.set()
        try:
            await asyncio.sleep(3600)
        finally:
            ended.set()

    monkeypatch.setattr(near, "warm", warm)
    monkeypatch.setattr(public, "in_maintenance", lambda: held)
    app = public.create_public_app()
    async with asyncio.timeout(20), app.router.lifespan_context(app):
        await asyncio.sleep(0.05)
        assert begun.is_set() is not held and not ended.is_set()
    await asyncio.sleep(0)
    assert ended.is_set() is not held


async def test_a_start_without_its_tables_says_so_and_goes_on(
    model_dir: Path, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.INFO)

    def units() -> near.Unit:
        raise RuntimeError("no table")

    await near.warm(units)
    assert "search.warming_skipped" in {r.getMessage() for r in caplog.records}


async def test_a_request_that_goes_away_gives_its_waiting_place_up(
    session: AsyncSession, ready: EmbeddingIndex, model_dir: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """RA12-9: what waits for a place is not embedded for nobody."""
    slow = Slow()
    monkeypatch.setitem(embedder._LOADED, model_dir, (slow, 0.0))
    units = unit_of(session)
    for _ in range(near.SLOTS):
        assert await near.prepare(units, ready.org_id, "Urlaub", wait=0.02) is None
    gone = asyncio.create_task(near.prepare(units, ready.org_id, "Urlaub", wait=30))
    await _until(lambda: len(near._WORKING) > near.SLOTS)
    gone.cancel()
    with pytest.raises(asyncio.CancelledError):
        await gone
    slow.go.set()
    await _until(lambda: not near._WORKING)
    assert len(slow.calls) == near.SLOTS


async def test_one_person_never_takes_every_place(
    session: AsyncSession, ready: EmbeddingIndex, model_dir: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    slow = Slow()
    monkeypatch.setitem(embedder._LOADED, model_dir, (slow, 0.0))
    units, busy = unit_of(session), _count("busy")
    one, other = uuid.uuid4(), uuid.uuid4()
    hers = []
    for n in range(near.PER_PERSON):
        hers.append(
            asyncio.create_task(near.prepare(units, ready.org_id, "Urlaub", wait=30, asker=one))
        )
        await _until(lambda n=n: near._ASKING[one] > n)  # type: ignore[misc]
    assert await near.prepare(units, ready.org_id, "Urlaub", wait=30, asker=one) is None
    assert _count("busy") == busy + 1
    theirs = asyncio.create_task(near.prepare(units, ready.org_id, "Urlaub", wait=30, asker=other))
    slow.go.set()
    assert None not in await asyncio.gather(theirs, *hers)
    await _until(lambda: not near._WORKING)
    assert not near._ASKING


async def test_a_failing_model_is_full_text_and_says_no_word_of_the_query(
    session: AsyncSession,
    ready: EmbeddingIndex,
    model_dir: Path,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    class Failing(FakeEmbedder):
        def embed(self, texts: list[str], *, query: bool) -> list[list[float]]:
            raise RuntimeError(" ".join(texts))

    monkeypatch.setitem(embedder._LOADED, model_dir, (Failing(), 0.0))
    caplog.set_level(logging.DEBUG)
    before = _count("failed")
    assert await near.prepare(unit_of(session), ready.org_id, SECRET) is None
    assert _count("failed") == before + 1
    assert "search.query_embedding_failed" in {r.getMessage() for r in caplog.records}
    assert "Zebra" not in str([r.__dict__ for r in caplog.records])


def test_every_outcome_is_there_from_the_start_and_no_other_word_is_taken() -> None:
    for outcome in near.OUTCOMES:
        assert REGISTRY.get_sample_value("herd_search_total", {"outcome": outcome}) is not None
    with pytest.raises(ValueError):
        near.counted("Urlaub")
