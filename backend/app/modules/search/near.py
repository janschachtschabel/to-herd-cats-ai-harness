"""The query's vector (plan M5 rest decisions 14 and 17, task 12), or None: then the
search is full text, exactly as without a model.

`prepare(units, org_id, q)`: a short transaction finds the organisation's ready
generation of the fixed model; with none open, the model of this process turns the
query into its vector, in a thread. So a caller prepares before it opens the
transaction it searches in: the search route (`SearchService`, `between`), a run's step
(`ToolSpec.ahead`, in the worker, whose index loop holds the model anyway) and `/mcp`.

- The model loads in the background (`embedder.loaded`, tried again as it says), begun
  by the API's start (`warm`) or by the first search, and only where a generation is
  ready.
- `WAIT` (0.2 s) for all of it, a load still going on included, then full text. Only a
  combined list's further page, which has no other way on, waits `PAGE_WAIT` (5 s;
  loading took 2.4 s; review RA12-1).
- At most `SLOTS` work at once in the process (`core/slot_gate.py`), `QUEUE` more wait
  within the same time, first come first served; one person (`asker`) holds at most
  `PER_PERSON` of these places, so nobody crowds the others out. Whoever goes away or
  comes too late gives up a place not begun; one begun is kept until its thread is done
  (review RA12-9).
- A lookup that fails is a search by words like a failing model (review RA12-8); it
  runs in a savepoint, so the caller's transaction stays usable.
- A ticket's key, a quoted phrase and an excluded word (`-wort`) say exactly what is
  wanted: no vector (`exact_input`).

Each search is counted by a fixed word (`near_metrics.py`); the query is in no log,
metric or error, a failure logged by its type alone.
"""

import asyncio
import logging
import re
import time
import uuid
from collections import Counter
from collections.abc import Callable
from concurrent.futures import Future, ThreadPoolExecutor
from contextlib import AbstractAsyncContextManager
from dataclasses import dataclass, field
from weakref import WeakKeyDictionary

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings, get_settings
from app.core.slot_gate import SlotGate
from app.modules.search import embedder, model
from app.modules.search.embedder import Embedder
from app.modules.search.generation_repository import GenerationRepository
from app.modules.search.near_metrics import EMBEDDING, OUTCOMES, counted
from app.modules.tickets.search import key_number

__all__ = ["OUTCOMES", "Near", "counted", "exact_input", "prepare", "warm"]

logger = logging.getLogger(__name__)

MAX_QUERY_CHARS = 1000
WAIT = 0.2
PAGE_WAIT = 5.0  # a further page of a combined list, which only the vector continues
SLOTS = 2
QUEUE = 8
PER_PERSON = 3
_OPERATOR = re.compile(r'"|(?:^|\s)-\w')

Unit = AbstractAsyncContextManager[AsyncSession]
Units = Callable[[], Unit]  # a transaction of its own, committed at its end


@dataclass(frozen=True, slots=True)
class Near:
    """A query's vector and the generation it is compared with (plain values)."""

    index_id: uuid.UUID
    vector: list[float] = field(repr=False)


class Busy(Exception):  # noqa: N818 (a state: too many at once)
    pass


def query_of(q: str) -> str:
    """What is searched for: the input without its outer blanks, cut."""
    return q.strip()[:MAX_QUERY_CHARS]


def exact_input(q: str) -> bool:
    return not q or key_number(q) is not None or _OPERATOR.search(q) is not None


async def prepare(
    units: Units,
    org_id: uuid.UUID,
    q: str,
    *,
    wait: float = WAIT,
    asker: uuid.UUID | None = None,
) -> Near | None:
    q = query_of(q)
    found, outcome = await _prepare(units, org_id, q, wait, asker)
    if q:
        counted(outcome)
    return found


async def _prepare(
    units: Units, org_id: uuid.UUID, q: str, wait: float, asker: uuid.UUID | None
) -> tuple[Near | None, str]:
    if exact_input(q):
        return None, "words"
    settings = get_settings()
    if not embedder.wanted(settings):
        return None, "no_model"
    try:
        async with units() as session, session.begin_nested():
            index_id = await GenerationRepository(session).ready(org_id, model.NAME)
    except Exception as error:  # noqa: BLE001 - words still find
        logger.warning("search.generation_lookup_failed", extra={"error": type(error).__name__})
        return None, "failed"
    if index_id is None:
        return None, "no_index"
    until = time.monotonic() + wait
    at_hand, tried = embedder.at_hand(settings)
    if at_hand is None:
        loading = _load(settings)
        if tried:
            return None, "no_model"
        await asyncio.wait({asyncio.wrap_future(loading)}, timeout=wait)
        at_hand, tried = embedder.at_hand(settings)
        if at_hand is None:
            return None, "no_model" if tried else "loading"
    if asker is not None and _ASKING[asker] >= PER_PERSON:
        return None, "busy"
    vector, outcome = await _awaited(at_hand, q, until - time.monotonic(), asker)
    return (None if vector is None else Near(index_id, vector)), outcome


async def _awaited(
    at_hand: Embedder, q: str, wait: float, asker: uuid.UUID | None
) -> tuple[list[float] | None, str]:
    begun = asyncio.Event()
    task = asyncio.create_task(_embed(at_hand, q, begun))
    _WORKING.add(task)
    task.add_done_callback(_WORKING.discard)
    if asker is not None:
        _ASKING[asker] += 1
        task.add_done_callback(lambda _: _left(asker))
    try:
        await asyncio.wait({task}, timeout=max(wait, 0.0))
    finally:
        if not begun.is_set():
            task.cancel()  # too late or gone away: nobody needs its place any more
    if task.done() and not task.cancelled():
        return task.result()
    return None, "timeout" if begun.is_set() else "busy"


def _left(asker: uuid.UUID) -> None:
    _ASKING[asker] -= 1
    if not _ASKING[asker]:
        del _ASKING[asker]


async def warm(units: Units) -> None:
    """At the API's start: the model begins to load where any organisation could search
    with it. Never raises; whatever fails, the first search begins it."""
    settings = get_settings()
    if not embedder.wanted(settings):
        return
    try:
        async with units() as session:
            wanted = await GenerationRepository(session).any_ready(model.NAME)
    except Exception as error:  # noqa: BLE001 - a start before the migration, say
        logger.info("search.warming_skipped", extra={"error": type(error).__name__})
        return
    if wanted:
        _load(settings)


_ASKING: Counter[uuid.UUID] = Counter()  # places held or waited for, by person
_WORKING: set[asyncio.Task[tuple[list[float] | None, str]]] = set()  # held until they end
_THREADS = ThreadPoolExecutor(SLOTS, thread_name_prefix="herd-query")
_LOADER = ThreadPoolExecutor(1, thread_name_prefix="herd-model")
_loading: Future[None] | None = None
_GATES: "WeakKeyDictionary[asyncio.AbstractEventLoop, SlotGate]" = WeakKeyDictionary()


def _load(settings: Settings) -> Future[None]:
    global _loading
    if _loading is None or _loading.done():
        _loading = _LOADER.submit(_begin, settings)
    return _loading


def _begin(settings: Settings) -> None:
    """Answers nothing: a kept future would keep a removed model in memory."""
    embedder.loaded(settings)


def _gate() -> SlotGate:
    loop = asyncio.get_running_loop()
    if (found := _GATES.get(loop)) is None:
        found = _GATES[loop] = SlotGate(SLOTS, QUEUE, PAGE_WAIT, busy=Busy)
    return found


async def _embed(at_hand: Embedder, q: str, begun: asyncio.Event) -> tuple[list[float] | None, str]:
    """Never raises; nobody may be left to hear it."""
    try:
        async with _gate().slot():
            begun.set()
            loop = asyncio.get_running_loop()
            return await loop.run_in_executor(_THREADS, _vector, at_hand, q), "hybrid"
    except Busy:
        return None, "busy"
    except Exception as error:  # noqa: BLE001 - whatever the model does, words still find
        logger.warning("search.query_embedding_failed", extra={"error": type(error).__name__})
        return None, "failed"


def _vector(at_hand: Embedder, q: str) -> list[float]:
    began = time.perf_counter()
    (vector,) = at_hand.embed([q], query=True)
    EMBEDDING.observe(time.perf_counter() - began)
    return vector
