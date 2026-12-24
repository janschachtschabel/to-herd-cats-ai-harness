"""The semantic index's loop (plan M5 rest decisions 15, 17, task 11): a loop of its
own in the worker (roles `worker` and `all`), beside the conversion loop.

A round deletes a share of every retired generation (`indexer.sweep`, model or not),
loads the model (`embedder.loaded`, in a thread; none: that is all, the search stays
full text), gives every organisation without a generation its first (`indexer.first`,
`FIRST_AT_ONCE` a round) and settles what is built (`indexer.settle`, also a
generation whose last job went with its source). Then it works up to `AT_ONCE` due jobs
of generations built by this model, each claimed only when its turn comes
(`lease_repository.claim`), those of a generation in use before those of one being
built (review M5 RA11-7, RA11-9), and settles again:

1. a short transaction reads the job at its claimed lease and version and its source
   (`SourceRepository.read`: text, its version, eligibility by decision 15); chunks
   that stand at that version (a move, a policy that still allows the model) are left;
2. with no transaction: the text cut (`chunks.split`) and embedded in batches of
   `HERD_INDEX_BATCH`, texts of a like length together (`embedder.by_length`), in
   `asyncio.to_thread`; before each batch the lease is looked at and, half run out,
   renewed (gone: `lost`), and the job's version (the text is old: `changed`): nothing
   is embedded any more;
3. one transaction, while not in maintenance (`_settled`): the generation, the source's
   rows and the job held (`index_repository.py` says how), the source judged again, the
   chunks replaced, the job deleted. Anything changed or busy: `changed`, due again: a
   changed text after its rest, urgent before or not, anything else in 5 s (RC11-2).

A source gone or not eligible (`none`, `restricted` without `local`, locked, trashed, a
file not converted) loses its chunks (`removed`). A failing model or a failing write
counts against the job (`attempts`; due again after 1, 2 minutes; the third drops it:
`failed`) and never ends the round. Each outcome is counted after its commit
(`herd_index_jobs_total`). Never a text in a log.
"""

import asyncio
import logging
import uuid
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timedelta

from sqlalchemy.exc import DBAPIError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.clock import SYSTEM_CLOCK, Clock
from app.core.config import Settings, get_settings
from app.core.db import Database
from app.core.db_errors import is_timeout
from app.core.repository import limit_time
from app.modules.calendars.lease_repository import claim
from app.modules.maintenance.cache import in_maintenance
from app.modules.search import chunks, embedder, index_metrics, indexer
from app.modules.search.chunk_models import MAX_ATTEMPTS, IndexJob, IndexState
from app.modules.search.embedder import Embedder
from app.modules.search.generation_repository import GenerationRepository
from app.modules.search.index_repository import IndexRepository, ToIndex, of_model
from app.modules.search.source_repository import Source, SourceRepository
from app.worker.round_loop import RoundLoop

logger = logging.getLogger(__name__)

AT_ONCE = 16
FIRST_AT_ONCE = 10
SWEEP_BATCH = 500
SWEEPS = 20
LEASE = timedelta(minutes=10)
POLL_SECONDS = 5.0
RETRY = timedelta(minutes=1)
# Below PostgreSQL's `deadlock_timeout` (1 s): a switch that meets writers gives way.
SETTLE_LOCK_MS = 500
SETTLE_STATEMENT_MS = 60_000

Load = Callable[[Settings], Embedder | None]
Pieces = list[tuple[str, list[float]]]


@dataclass
class Claimed:
    id: uuid.UUID
    until: datetime
    version: int


class Lost(Exception):
    """The job's lease ran out: another worker may have it."""


class Changed(Exception):
    """The job's version rose: what is being embedded is old."""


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
        more = await self._sweep()
        model = await asyncio.to_thread(self.load, self.settings())
        if model is None:
            return more
        await self._first(model)
        switched = await self._settle(model)
        worked = 0
        while worked < AT_ONCE and not self.paused():
            job = await self._claim(model)
            if job is None:
                break
            worked += 1
            outcome = await self.one(model, job)
            if outcome is not None:
                index_metrics.counted(outcome)
        if worked:
            switched |= await self._settle(model)
        return more or switched or worked == AT_ONCE

    async def _sweep(self) -> bool:
        """A share of the retired generations deleted; whether more may be left."""
        async with self.database.session_factory() as session:
            retired = await GenerationRepository(session).retired()
        for _ in range(SWEEPS):
            if not retired or self.paused():
                return False
            async with self.database.session_factory() as session, session.begin():
                if not await indexer.sweep(session, retired[0], SWEEP_BATCH):
                    retired.pop(0)
        return bool(retired)

    async def _first(self, model: Embedder) -> None:
        async with self.database.session_factory() as session:
            orgs = await GenerationRepository(session).orgs_without(FIRST_AT_ONCE)
        for org_id in orgs:
            async with self.database.session_factory() as session, session.begin():
                await indexer.first(session, org_id, model.name, self.clock.now())

    async def _settle(self, model: Embedder) -> bool:
        """Every generation built to its end turned ready; whether one was. One whose
        writers are still open is left for the next round."""
        async with self.database.session_factory() as session:
            built = [g.id for g in await GenerationRepository(session).unsettled(model.name)]
        switched = False
        for index_id in built:
            try:
                async with self.database.session_factory() as session, session.begin():
                    await limit_time(session, SETTLE_LOCK_MS, SETTLE_STATEMENT_MS)
                    switched |= await indexer.settle(session, index_id, self.clock.now())
            except DBAPIError as exc:
                if not is_timeout(exc):
                    raise
                logger.info("index.settle_waits")
        return switched

    async def _claim(self, model: Embedder) -> Claimed | None:
        async with self.database.session_factory() as session, session.begin():
            for state in (IndexState.READY, IndexState.BUILDING):
                claimed = await claim(
                    session,
                    IndexJob,
                    now=self.clock.now(),
                    lease=LEASE,
                    limit=1,
                    among=of_model(model.name, state),
                )
                if claimed:
                    return Claimed(*claimed[0])
        return None

    async def one(self, model: Embedder, claimed: Claimed) -> str | None:
        async with self.database.session_factory() as session, session.begin():
            repo = IndexRepository(session)
            job = await repo.job(claimed.id, claimed.until, claimed.version)
            if job is not None:
                sources = SourceRepository(session)
                source = await sources.read(job.org_id, job.source_type, job.source_id)
                stands = source is not None and await repo.stands(job, source.version)
        if job is None:  # changed since the claim, or gone with its source
            return await self._release(claimed)
        pieces: Pieces | None = None
        try:
            if source is not None and source.eligible and not stands:
                texts = chunks.split(chunks.source_text(source.title, source.body))
                pieces = list(zip(texts, await self._embed(model, claimed, texts), strict=True))
        except Lost:
            return "lost"
        except Changed:
            return await self._release(claimed, job)
        except Exception as exc:  # the model failed: counted against the job
            logger.warning("index.embedding_failed", extra={"error": type(exc).__name__})
            return await self._failed(claimed)
        if self.paused():  # maintenance began meanwhile: the lease runs out
            return None
        try:
            async with self.database.session_factory() as session, session.begin():
                outcome = await self._write(session, claimed, job, source, pieces)
        except Exception as exc:  # writing failed: counted like a failing model
            logger.warning("index.write_failed", extra={"error": type(exc).__name__})
            return await self._failed(claimed)
        return outcome or await self._release(claimed, job if pieces is not None else None)

    async def _embed(self, model: Embedder, job: Claimed, texts: list[str]) -> list[list[float]]:
        vectors: list[list[float]] = [[] for _ in texts]
        for batch in embedder.by_length(texts, self.settings().index_batch):
            await self._hold_lease(job)
            part = [texts[i] for i in batch]
            for i, vector in zip(
                batch, await asyncio.to_thread(model.embed, part, query=False), strict=True
            ):
                vectors[i] = vector
        return vectors

    async def _hold_lease(self, job: Claimed) -> None:
        now = self.clock.now()
        if now >= job.until:
            raise Lost
        renewing = job.until - now <= LEASE / 2
        async with self.database.session_factory() as session, session.begin():
            repo = IndexRepository(session)
            if await repo.job(job.id, job.until, job.version) is None:
                raise Changed  # or gone: `_release` finds out
            if renewing and not await repo.renew(job.id, job.until, now + LEASE):
                raise Lost
        if renewing:
            job.until = now + LEASE

    async def _write(
        self,
        session: AsyncSession,
        claimed: Claimed,
        job: ToIndex,
        read: Source | None,
        pieces: Pieces | None,
    ) -> str | None:
        """The outcome; None: changed or busy, to be released once this transaction (which
        wrote nothing) ended."""
        repo, sources = IndexRepository(session), SourceRepository(session)
        if not await repo.hold_generation(job.index_id):
            return "lost"  # retired meanwhile: swept with its jobs
        if not await sources.hold(job.org_id, job.source_type, job.source_id):
            return None
        held = await repo.held_job(claimed.id, claimed.until)
        if held is None or held.version != claimed.version:
            return None
        now = await sources.read(job.org_id, job.source_type, job.source_id)
        if now is None or not now.eligible:
            await repo.replace_chunks(job, 0, [])
            await repo.done(held)
            return "removed"
        if read is None or not read.eligible or now.version != read.version:
            return None
        if pieces is None:
            await repo.done(held)
            return "unchanged"
        await repo.replace_chunks(job, read.version, pieces)
        await repo.done(held)
        return "indexed"

    async def _release(self, claimed: Claimed, embedded: ToIndex | None = None) -> str:
        """`embedded`: the job as read before its text was embedded (None: nothing was).
        What makes a job urgent sets its `queued_at` anew; a changed text does not."""
        async with self.database.session_factory() as session, session.begin():
            repo = IndexRepository(session)
            held = await repo.held_job(claimed.id, claimed.until, wait=True)
            if held is None:
                return "lost"
            rests = held.due_at > held.queued_at or (
                embedded is not None and held.queued_at == embedded.queued_at
            )
            await repo.release(held, text_changed=rests and held.version != claimed.version)
        return "changed"

    async def _failed(self, claimed: Claimed) -> str:
        async with self.database.session_factory() as session, session.begin():
            repo = IndexRepository(session)
            held = await repo.held_job(claimed.id, claimed.until, wait=True)
            if held is None:
                return "lost"
            if held.attempts + 1 >= MAX_ATTEMPTS:
                await repo.done(held)
                return "failed"
            await repo.failed(held, self.clock.now() + RETRY * 2**held.attempts)
        return "retried"
