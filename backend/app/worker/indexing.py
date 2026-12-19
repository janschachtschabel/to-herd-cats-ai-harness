"""The semantic index's loop (plan M5 rest decisions 15, 17, task 11): a loop of its
own in the worker (roles `worker` and `all`), beside the conversion loop.

A round loads the model once per process (`embedder.loaded`, in a thread; none: the
round does nothing, the search stays full text), gives every organisation without a
generation its first (`indexer.first`, `FIRST_AT_ONCE` a round), then claims up to
`AT_ONCE` due jobs of generations built by this model (`lease_repository.claim`,
`among=`; a generation of another model waits for one) and works them one by one:

1. a short transaction reads the job at its claimed lease and version and its source
   (`IndexRepository.source`: text, version, eligibility by decision 15);
2. with no transaction: the text cut (`chunks.split`) and embedded in batches of
   `HERD_INDEX_BATCH` (64) in `asyncio.to_thread`;
3. one transaction, while not in maintenance: the source's row held first (its
   version must still be the one read, else the job is due again: `changed`), then the
   job (lease and version claimed, else `changed`, or `lost` when the lease went), the
   chunks replaced, the job deleted, the generation settled (`indexer.settle`).

A source gone or not eligible (`none`, `restricted` without `local`, locked, trashed,
a file not converted) loses its chunks (`removed`). A failing model counts against the
job (`attempts`; due again after 1, 2 minutes; the third drops it: `failed`). Each
outcome is counted after its commit (`herd_index_jobs_total`). Never a text in a log.
"""

import asyncio
import logging
import uuid
from collections.abc import Callable
from datetime import datetime, timedelta

from sqlalchemy import select

from app.core.clock import SYSTEM_CLOCK, Clock
from app.core.config import Settings, get_settings
from app.core.db import Database
from app.modules.calendars.lease_repository import claim
from app.modules.maintenance.cache import in_maintenance
from app.modules.search import chunks, embedder, index_metrics, indexer
from app.modules.search.chunk_models import MAX_ATTEMPTS, EmbeddingIndex, IndexJob
from app.modules.search.embedder import Embedder
from app.modules.search.index_repository import IndexRepository, ToIndex
from app.worker.round_loop import RoundLoop

logger = logging.getLogger(__name__)

AT_ONCE = 16
FIRST_AT_ONCE = 10
LEASE = timedelta(minutes=10)
POLL_SECONDS = 5.0
RETRY = timedelta(minutes=1)

Load = Callable[[Settings], Embedder | None]


class IndexLoop(RoundLoop):
    poll_seconds = POLL_SECONDS
    failed_event = "index.round_failed"

    def __init__(
        self,
        database: Database,
        *,
        clock: Clock = SYSTEM_CLOCK,
        paused: Callable[[], bool] = in_maintenance,
        settings: Callable[[], Settings] = get_settings,
        load: Load = embedder.loaded,
    ) -> None:
        self.database = database
        self.clock = clock
        self.paused = paused
        self.settings = settings
        self.load = load

    async def round(self) -> bool:
        if self.paused():
            return False
        model = await asyncio.to_thread(self.load, self.settings())
        if model is None:
            return False
        await self._first(model)
        async with self.database.session_factory() as session, session.begin():
            claimed = await claim(
                session,
                IndexJob,
                now=self.clock.now(),
                lease=LEASE,
                limit=AT_ONCE,
                among=IndexJob.index_id.in_(
                    select(EmbeddingIndex.id).where(EmbeddingIndex.model == model.name)
                ),
            )
        for job_id, until, version in claimed:
            outcome = await self.one(model, job_id, until, version)
            if outcome is not None:
                index_metrics.counted(outcome)
        return len(claimed) == AT_ONCE

    async def _first(self, model: Embedder) -> None:
        async with self.database.session_factory() as session, session.begin():
            orgs = await IndexRepository(session).orgs_without_index(FIRST_AT_ONCE)
        for org_id in orgs:
            async with self.database.session_factory() as session, session.begin():
                await indexer.first(session, org_id, model.name, self.clock.now())

    async def one(
        self, model: Embedder, job_id: uuid.UUID, until: datetime, version: int
    ) -> str | None:
        async with self.database.session_factory() as session, session.begin():
            repo = IndexRepository(session)
            job = await repo.job(job_id, until, version)
            if job is None:
                return None
            source = await repo.source(job.org_id, job.source_type, job.source_id)
        if source is None or not source.eligible:
            return await self._write(job, job_id, until, version, None, [])
        texts = chunks.split(chunks.source_text(source.title, source.body))
        try:
            vectors = await self._embed(model, texts)
        except Exception as exc:  # the model failed: counted against the job
            logger.warning("index.embedding_failed", extra={"error": type(exc).__name__})
            return await self._failed(job_id, until)
        return await self._write(job, job_id, until, version, source.version,
                                 list(zip(texts, vectors, strict=True)))  # fmt: skip

    async def _embed(self, model: Embedder, texts: list[str]) -> list[list[float]]:
        batch = self.settings().index_batch
        vectors: list[list[float]] = []
        for start in range(0, len(texts), batch):
            part = texts[start : start + batch]
            vectors += await asyncio.to_thread(model.embed, part, query=False)
        return vectors

    async def _write(
        self,
        job: ToIndex,
        job_id: uuid.UUID,
        until: datetime,
        version: int,
        read: int | None,
        pieces: list[tuple[str, list[float]]],
    ) -> str | None:
        if self.paused():  # maintenance began meanwhile: the lease runs out
            return None
        async with self.database.session_factory() as session, session.begin():
            repo = IndexRepository(session)
            now_version = await repo.source_version(job.org_id, job.source_type, job.source_id)
            held = await repo.held_job(job_id, until)
            if held is None:
                return "lost"
            if held.version != version or (read is not None and now_version != read):
                await repo.release(held)
                return "changed"
            if read is None:
                await repo.forget_source(job)
            else:
                await repo.replace_chunks(job, read, pieces)
            await repo.done(held)
            await session.flush()
            await indexer.settle(session, job.index_id, self.clock.now())
        return "removed" if read is None else "indexed"

    async def _failed(self, job_id: uuid.UUID, until: datetime) -> str | None:
        async with self.database.session_factory() as session, session.begin():
            repo = IndexRepository(session)
            held = await repo.held_job(job_id, until)
            if held is None:
                return None
            if held.attempts + 1 >= MAX_ATTEMPTS:
                await repo.done(held)
                await session.flush()
                await indexer.settle(session, held.index_id, self.clock.now())
                return "failed"
            await repo.failed(held, self.clock.now() + RETRY * 2**held.attempts)
        return "retried"
