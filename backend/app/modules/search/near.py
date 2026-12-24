"""The query's vector (plan M5 rest decisions 14 and 17, task 12), or None: then the
search is full text, exactly as without a model.

`prepare(units, org_id, q)`: a short transaction finds the organisation's ready
generation of the fixed model; with none open, the model of this process turns the
query into its vector, in a thread. So a caller prepares before it opens the
transaction it searches in: the search route (`SearchService`, `between`), a run's step
(`ToolSpec.ahead`, in the worker, whose index loop holds the model anyway) and `/mcp`.

- Nobody waits for the model to load: the first search begins it in the background
  (`embedder.loaded`, tried again as it says) and is full text; only an organisation
  with a ready generation begins it.
- `WAIT` (0.2 s) for the vector, then full text. At most `SLOTS` work at once in the
  process (`core/slot_gate.py`), `QUEUE` more wait within the same time; one that comes
  too late keeps its place until its thread is done.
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

__all__ = ["OUTCOMES", "Near", "counted", "exact_input", "prepare"]

logger = logging.getLogger(__name__)

MAX_QUERY_CHARS = 1000
WAIT = 0.2
PAGE_WAIT = 2.0  # a further page of a combined list, which only the vector continues
SLOTS = 2
QUEUE = 8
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


async def prepare(units: Units, org_id: uuid.UUID, q: str, *, wait: float = WAIT) -> Near | None:
    q = query_of(q)
    found, outcome = await _prepare(units, org_id, q, wait)
    if q:
        counted(outcome)
    return found


async def _prepare(units: Units, org_id: uuid.UUID, q: str, wait: float) -> tuple[Near | None, str]:
    if exact_input(q):
        return None, "words"
    settings = get_settings()
    if settings.model_dir is None:
        return None, "no_model"
    async with units() as session:
        index_id = await GenerationRepository(session).ready(org_id, model.NAME)
    if index_id is None:
        return None, "no_index"
    at_hand, tried = embedder.at_hand(settings)
    if at_hand is None:
        _load(settings)
        return None, "no_model" if tried else "loading"
    begun = asyncio.Event()
    task = asyncio.create_task(_embed(at_hand, q, begun))
    _WORKING.add(task)
    task.add_done_callback(_WORKING.discard)
    await asyncio.wait({task}, timeout=wait)
    if not task.done():
        if begun.is_set():
            return None, "timeout"
        task.cancel()  # still waiting for a place: nobody needs it any more
        return None, "busy"
    vector, outcome = task.result()
    return (None if vector is None else Near(index_id, vector)), outcome


_WORKING: set[asyncio.Task[tuple[list[float] | None, str]]] = set()  # held until they end
_THREADS = ThreadPoolExecutor(SLOTS, thread_name_prefix="herd-query")
_LOADER = ThreadPoolExecutor(1, thread_name_prefix="herd-model")
_loading: Future[Embedder | None] | None = None
_GATES: "WeakKeyDictionary[asyncio.AbstractEventLoop, SlotGate]" = WeakKeyDictionary()


def _load(settings: Settings) -> None:
    global _loading
    if _loading is None or _loading.done():
        _loading = _LOADER.submit(embedder.loaded, settings)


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
