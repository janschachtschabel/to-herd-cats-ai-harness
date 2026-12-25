"""Generations of the semantic index (plan M5 rest decision 15, task 11).

- `first(session, org_id, model, now)`: an organisation without any generation gets
  its first, `building`, with a job for every source (the worker does it once it has
  a model; before that no trigger writes a job, U5). Under the advisory lock a writer
  that saw no generation holds shared, so what is committed is seeded and what comes
  later sees the generation (review M5 RA11-4); while such a writer is open: None, the
  next round tries again.
- `start(session, org_id, model, now)`: a new generation beside the ready one ("Neu
  indexieren"); 409 `embedding_index.building` while this model builds one. One that
  another model was building is given up (no worker would ever finish it, RA11-8), and
  so is one that failed (MC5-1). It waits for open writers for `START_LOCK_MS` at
  most, else 409 `embedding_index.busy`: below PostgreSQL's `deadlock_timeout` (1 s), so
  in a circle it gives way, never somebody's save (RC11-5).
- `replace(session, org_id, model, now)`: `start` by the worker itself, for an index an
  earlier release's model built (`model.EARLIER`): its vectors say nothing to today's.
- `settle(session, index, now)`: a building generation worked to its end (no job urgent
  or leased; a changed text at rest is worked in it afterwards, RC11-1) turns ready and
  the one before is retired, in one short transaction: a search sees the old generation
  or the new one, never a half-built one, and no writer waits for the old one's chunks
  to be deleted (RA11-3). Sources it gave up are due again in it, but if more than one
  and more than one in a hundred failed, or nothing got in at all, it stays `building`,
  shown as failed, and the one before stays in use (`generation_repository.BUILT`,
  MC5-1). Call it holding nothing: it locks the organisation's generations (RA11-6).
- `sweep(session, index_id, limit)`: a batch of a retired generation deleted, at last
  the generation; whether anything went.
"""

import uuid
from datetime import datetime

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import Conflict
from app.modules.search.chunk_models import EmbeddingIndex, IndexState
from app.modules.search.generation_repository import GenerationRepository

BUILDING = "embedding_index.building"
START_LOCK_MS = 500


async def first(
    session: AsyncSession, org_id: uuid.UUID, model: str, now: datetime
) -> EmbeddingIndex | None:
    repo = GenerationRepository(session)
    if not await repo.try_first(org_id) or await repo.lock(org_id):
        return None
    return await _begin(repo, org_id, 1, model, now)


async def start(
    session: AsyncSession, org_id: uuid.UUID, model: str, now: datetime
) -> EmbeddingIndex:
    repo = GenerationRepository(session)
    generations = await repo.lock_to_start(org_id, START_LOCK_MS)
    failures = await repo.failures(org_id)
    for g in generations:
        if g.state == IndexState.BUILDING:
            if g.model == model and not failures[g.id][1]:
                raise Conflict(code=BUILDING)
            g.state = IndexState.RETIRED
    await session.flush()
    generation = max((g.generation for g in generations), default=0) + 1
    return await _begin(repo, org_id, generation, model, now)


async def replace(session: AsyncSession, org_id: uuid.UUID, model: str, now: datetime) -> bool:
    """Whether it began: False while a writer is open, the next round tries again. The
    transaction is of no more use then, so call it in one of its own."""
    try:
        await start(session, org_id, model, now)
    except Conflict:
        return False
    return True


async def _begin(
    repo: GenerationRepository, org_id: uuid.UUID, generation: int, model: str, now: datetime
) -> EmbeddingIndex:
    index = await repo.add(org_id, generation, model, now)
    await repo.seed(index, now)
    await repo.session.flush()
    await settle(repo.session, index.id, now)
    return index


async def settle(session: AsyncSession, index_id: uuid.UUID, now: datetime) -> bool:
    """Whether the generation turned ready now."""
    repo = GenerationRepository(session)
    found = await session.get(EmbeddingIndex, index_id)
    if found is None:
        return False
    generations = await repo.lock(found.org_id)
    index = next((g for g in generations if g.id == index_id), None)
    if index is None or index.state != IndexState.BUILDING or not await repo.built(index_id):
        return False
    for other in generations:
        if other.state == IndexState.READY:
            other.state = IndexState.RETIRED
    await session.flush()
    index.state = IndexState.READY
    index.ready_at = now
    failed = await repo.try_again(index_id, now)
    index.jobs_done = max(index.jobs_total - failed, 0)
    await session.flush()
    return True


async def sweep(session: AsyncSession, index_id: uuid.UUID, limit: int) -> bool:
    repo = GenerationRepository(session)
    return bool(await repo.drop_batch(index_id, limit)) or await repo.drop_empty(index_id)
