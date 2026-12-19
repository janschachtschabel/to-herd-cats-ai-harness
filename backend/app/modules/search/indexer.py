"""Generations of the semantic index (plan M5 rest decision 15, task 11).

- `first(session, org_id, model, now)`: an organisation without any generation gets
  its first, `building`, with a job for every source (the worker does it once it has
  a model; before that no trigger writes a job, U5).
- `start(session, org_id, model, now)`: a new generation beside the ready one ("Neu
  indexieren"); 409 `embedding_index.building` while one builds.
- `settle(session, index_id, now)`: a building generation without open jobs turns
  ready and every other generation of the organisation goes (with its chunks and
  jobs), in one transaction: a search sees the old generation or the new one, never a
  half-built one.
"""

import uuid
from datetime import datetime

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import Conflict
from app.modules.search import model as fixed
from app.modules.search.chunk_models import EmbeddingIndex, IndexState
from app.modules.search.index_repository import IndexRepository

BUILDING = "embedding_index.building"


async def first(
    session: AsyncSession, org_id: uuid.UUID, model: str, now: datetime
) -> EmbeddingIndex | None:
    repo = IndexRepository(session)
    if await repo.lock_generations(org_id):
        return None
    return await _begin(repo, org_id, 1, model, now)


async def start(
    session: AsyncSession, org_id: uuid.UUID, model: str, now: datetime
) -> EmbeddingIndex:
    repo = IndexRepository(session)
    generations = await repo.lock_generations(org_id)
    if any(g.state == IndexState.BUILDING for g in generations):
        raise Conflict(code=BUILDING)
    generation = max((g.generation for g in generations), default=0) + 1
    return await _begin(repo, org_id, generation, model, now)


async def _begin(
    repo: IndexRepository, org_id: uuid.UUID, generation: int, model: str, now: datetime
) -> EmbeddingIndex:
    index = await repo.add_generation(org_id, generation, model, fixed.DIMENSION, now)
    await repo.seed(index, now)
    await settle(repo.session, index.id, now)
    return index


async def settle(session: AsyncSession, index_id: uuid.UUID, now: datetime) -> bool:
    """Whether the generation turned ready now."""
    repo = IndexRepository(session)
    index = await session.get(EmbeddingIndex, index_id)
    if index is None or index.state != IndexState.BUILDING or await repo.open_jobs(index_id):
        return False
    for other in await repo.lock_generations(index.org_id):
        if other.id != index.id:
            await repo.drop(other)
    await session.flush()
    index.state = IndexState.READY
    index.ready_at = now
    index.jobs_done = index.jobs_total
    index.version += 1
    await session.flush()
    return True
