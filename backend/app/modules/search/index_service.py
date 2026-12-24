"""The semantic index's state and „Neu indexieren“ for admins (`ai.manage`; else 404
`ai.not_found`, plan M5 rest decision 17, task 11).

`state` answers the generations and whether this process's `HERD_MODEL_DIR` holds the
fixed model (`embedder.problem`: the manifest and files only, nothing loaded). `start`
begins a new generation (`indexer.start`: 409 `embedding_index.building` while the fixed
model builds one, one another model was building and a failed one are given up; 409
`embedding_index.busy` while a save stays open; 409
`embedding_index.model_missing` without the model here: a generation no worker could
build). Audited `embedding_index.started` (ids and the generation)."""

import asyncio

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.access import Action, Actor
from app.core.clock import SYSTEM_CLOCK, Clock
from app.core.config import get_settings
from app.core.errors import Conflict
from app.modules.ai.access import require_ai
from app.modules.audit.recorder import record
from app.modules.search import embedder, indexer, model
from app.modules.search.generation_repository import GenerationRepository
from app.modules.search.index_schemas import EmbeddingIndexOut, GenerationOut

MODEL_MISSING = "embedding_index.model_missing"


class IndexService:
    def __init__(self, session: AsyncSession, clock: Clock = SYSTEM_CLOCK) -> None:
        self.session = session
        self.clock = clock

    async def state(self, actor: Actor) -> EmbeddingIndexOut:
        await require_ai(self.session, actor, Action.AI_MANAGE)
        return await self._state(actor)

    async def start(self, actor: Actor) -> EmbeddingIndexOut:
        await require_ai(self.session, actor, Action.AI_MANAGE)
        if await asyncio.to_thread(embedder.problem, get_settings().model_dir) is not None:
            raise Conflict(code=MODEL_MISSING)
        index = await indexer.start(self.session, actor.org_id, model.NAME, self.clock.now())
        details = {"generation": index.generation, "jobs": index.jobs_total}
        await record(
            self.session, actor, "embedding_index.started", "embedding_index", index.id, details
        )
        return await self._state(actor)

    async def _state(self, actor: Actor) -> EmbeddingIndexOut:
        problem = await asyncio.to_thread(embedder.problem, get_settings().model_dir)
        repository = GenerationRepository(self.session)
        generations = await repository.live(actor.org_id)
        failures = await repository.failures(actor.org_id)
        return EmbeddingIndexOut(
            model=model.NAME,
            model_present=problem is None,
            model_problem=problem,
            semantic=problem is None
            and any(g.state == "ready" and g.model == model.NAME for g in generations),
            generations=[
                GenerationOut(
                    generation=g.generation,
                    state="failed" if failures[g.id][1] else g.state,
                    model=g.model,
                    matches=g.model == model.NAME,
                    jobs_total=g.jobs_total,
                    jobs_done=g.jobs_done,
                    jobs_failed=failures[g.id][0],
                    created_at=g.created_at,
                    ready_at=g.ready_at,
                )
                for g in generations
            ],
        )
