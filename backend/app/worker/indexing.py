"""The semantic index's loop (plan M5 rest decisions 15, 17, task 11): a loop of its
own in the worker (roles `worker` and `all`), beside the conversion loop.

A round deletes a share of every retired generation (`indexer.sweep`, model or not),
loads the model (`embedder.loaded`, in a thread; none: that is all, the search stays
full text), gives every organisation without a generation its first (`indexer.first`,
`FIRST_AT_ONCE` a round), replaces one that an earlier release's model built
(`indexer.replace`; the search is full text meanwhile) and settles what is built
(`indexer.settle`, also a generation whose last job went with its source). Then
it works up to `AT_ONCE` due jobs of generations built by this model, each
claimed only when its turn comes, its attempt counted with that (`index_claims.claimed`),
those of a generation in use before those of one being built (review M5 RA11-7,
RA11-9), and settles again:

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
uses up the attempt (`IndexRepository.failed`: tried again later, at last given up:
`failed`) and never ends the round; so does a source that takes the process down (no
memory for the model), whose lease runs out (audit AU1-5). `changed` gives the attempt
back, and so does a worker that stops in good order. Each outcome is counted after its
commit (`herd_index_jobs_total`). Never a text in a log.
"""

import asyncio
import logging
from collections.abc import Callable
from contextlib import suppress
from datetime import timedelta

from sqlalchemy.exc import DBAPIError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.clock import SYSTEM_CLOCK, Clock
from app.core.config import Settings, get_settings
from app.core.db import Database
from app.core.db_errors import is_timeout
from app.core.repository import limit_time
from app.modules.maintenance.cache import in_maintenance
from app.modules.search import chunks, embedder, index_metrics, indexer
from app.modules.search.embedder import Embedder
from app.modules.search.generation_repository import GenerationRepository
from app.modules.search.index_repository import IndexRepository, ToIndex
from app.modules.search.model import EARLIER
from app.modules.search.source_repository import Source, SourceRepository
from app.worker.index_claims import Claimed, claimed, give_back
from app.worker.round_loop import RoundLoop

logger = logging.getLogger(__name__)

AT_ONCE = 16
FIRST_AT_ONCE = 10
SWEEP_BATCH = 500
SWEEPS = 20
LEASE = timedelta(minutes=10)
POLL_SECONDS = 5.0
STOP_SECONDS = 5.0  # for giving a job back when the process stops
# Below PostgreSQL's `deadlock_timeout` (1 s): a switch that meets writers gives way.
SETTLE_LOCK_MS = 500
SETTLE_STATEMENT_MS = 60_000

Load = Callable[[Settings], Embedder | None]
Pieces = list[tuple[str, list[float]]]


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
        await self._replace(model)
        switched = await self._settle(model)
        worked = 0
        while worked < AT_ONCE and not self.paused():
            job = await claimed(self.database, model.name, self.clock.now(), LEASE)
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

    async def _replace(self, model: Embedder) -> None:
        async with self.database.session_factory() as session:
            repo = GenerationRepository(session)
            orgs = await repo.orgs_behind(model.name, EARLIER, FIRST_AT_ONCE)
        for org_id in orgs:
            async with self.database.session_factory() as session:
                if await indexer.replace(session, org_id, model.name, self.clock.now()):
                    await session.commit()
                    logger.info("index.replaced")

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

    async def one(self, model: Embedder, job: Claimed) -> str | None:
        if job.used_up:
            return await self._failed(job)
        try:
            return await self._work(model, job)
        except asyncio.CancelledError:  # an orderly stop: nothing counted, due as before
            with suppress(Exception):
                async with asyncio.timeout(STOP_SECONDS):
                    await give_back(self.database, job)
            raise

    async def _work(self, model: Embedder, claimed: Claimed) -> str | None:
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
            return await repo.failed(held, self.clock.now())
