"""SQL of the semantic index's jobs and chunks (plan M5 rest decision 15, task 11);
generations: `generation_repository.py`, what is indexed: `source_repository.py`.

A job is written in one transaction that never waits while it holds a row (review M5
RA11-3..RA11-6): its generation (`hold_generation`, before anything else), then the
source's rows (`SourceRepository.hold`: a page; a ticket; for a file its page, itself and its
conversion) and the job, each `SKIP LOCKED`: what somebody is changing right now is
busy, and the job is released for later. So a lock for AI commits either before the
write, which then sees it, or after it, when its trigger deletes the chunks written.
"""

import logging
import uuid
from dataclasses import dataclass
from datetime import datetime, timedelta

from sqlalchemy import (
    ColumnElement,
    case,
    delete,
    exists,
    func,
    insert,
    select,
    update,
)
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import aliased

from app.modules.search.chunk_models import (
    MAX_ATTEMPTS,
    TRIES_IN_USE,
    EmbeddingIndex,
    IndexJob,
    IndexState,
    SearchChunk,
    SourceType,
)

# As `herd_index_enqueue`: a changed text rests, at most so long after its first change.
REST = timedelta(minutes=1)
LONGEST_REST = timedelta(minutes=10)
BUSY = timedelta(seconds=5)
RETRY = timedelta(minutes=1)
LONGEST_RETRY = timedelta(hours=1)

# A change of a source given up may have set it to 0 meanwhile (`herd_index_enqueue`).
_ONE_BACK = func.greatest(IndexJob.attempts - 1, 0)

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class ToIndex:
    org_id: uuid.UUID
    index_id: uuid.UUID
    source_type: SourceType
    source_id: uuid.UUID
    queued_at: datetime


def of_model(model: str, state: IndexState) -> ColumnElement[bool]:
    """Jobs of the generations in this state that `model` builds or built; of one being
    built none it gave up."""
    jobs = IndexJob.index_id.in_(
        select(EmbeddingIndex.id).where(
            EmbeddingIndex.model == model, EmbeddingIndex.state == state
        )
    )
    return jobs & ~IndexJob.given_up() if state == IndexState.BUILDING else jobs


class IndexRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    # jobs

    async def backlog(self) -> int:
        """Jobs waiting for a generation in use or being built, of every organisation
        (the worker's gauge)."""
        live = select(EmbeddingIndex.id).where(EmbeddingIndex.state != IndexState.RETIRED)
        found = await self.session.scalar(
            select(func.count()).select_from(IndexJob).where(IndexJob.index_id.in_(live))
        )
        return int(found or 0)

    async def oldest_due(
        self, now: datetime, model: str, earlier: tuple[str, ...] = ()
    ) -> datetime | None:
        """The due time of the longest waiting job no lease holds of the generations in
        use that `model` built (every organisation): one being built is no lag. One of an
        `earlier` model counts too while nothing of `model` is being built in its place:
        nobody works it any more."""
        other = aliased(EmbeddingIndex)
        replacing = exists().where(
            other.org_id == EmbeddingIndex.org_id,
            other.model == model,
            other.state == IndexState.BUILDING,
        )
        left = IndexJob.index_id.in_(
            select(EmbeddingIndex.id).where(
                EmbeddingIndex.model.in_(earlier),
                EmbeddingIndex.state == IndexState.READY,
                ~replacing,
            )
        )
        return await self.session.scalar(
            select(func.min(IndexJob.due_at)).where(
                IndexJob.due_at <= now,
                (IndexJob.leased_until.is_(None)) | (IndexJob.leased_until <= now),
                of_model(model, IndexState.READY) | left,
            )
        )

    async def begun(self, job_id: uuid.UUID, state: IndexState) -> bool:
        """One attempt more on the job just claimed, before anything is read of it: a
        source that takes the whole process down counts too (audit AU1-5). False: its
        attempts were used up that way; nothing is worked any more, only `failed` told."""
        most = MAX_ATTEMPTS if state == IndexState.BUILDING else TRIES_IN_USE
        made = await self.session.execute(
            update(IndexJob)
            .where(IndexJob.id == job_id, IndexJob.attempts < most)
            .values(attempts=IndexJob.attempts + 1)
            .execution_options(synchronize_session=False)
        )
        return bool(made.rowcount)  # type: ignore[attr-defined]

    async def stopped(self, job_id: uuid.UUID, until: datetime) -> None:
        """The worker stops in good order: due as before, nothing counted."""
        await self.session.execute(
            update(IndexJob)
            .where(IndexJob.id == job_id, IndexJob.leased_until == until)
            .values(leased_until=None, attempts=_ONE_BACK)
            .execution_options(synchronize_session=False)
        )

    async def job(self, job_id: uuid.UUID, until: datetime, version: int) -> ToIndex | None:
        """The claimed job, still at its lease and version."""
        row = (
            await self.session.execute(
                select(
                    IndexJob.org_id,
                    IndexJob.index_id,
                    IndexJob.source_type,
                    IndexJob.source_id,
                    IndexJob.queued_at,
                ).where(
                    IndexJob.id == job_id,
                    IndexJob.leased_until == until,
                    IndexJob.version == version,
                )
            )
        ).one_or_none()
        return None if row is None else ToIndex(row[0], row[1], SourceType(row[2]), *row[3:])

    async def renew(self, job_id: uuid.UUID, until: datetime, new: datetime) -> bool:
        """The lease moved on to `new`, while it is still ours."""
        made = await self.session.execute(
            update(IndexJob)
            .where(IndexJob.id == job_id, IndexJob.leased_until == until)
            .values(leased_until=new)
            .execution_options(synchronize_session=False)
        )
        return bool(made.rowcount)  # type: ignore[attr-defined]

    async def held_job(
        self, job_id: uuid.UUID, until: datetime, *, wait: bool = False
    ) -> IndexJob | None:
        """The job at its lease, locked; None when the lease went or, without `wait`,
        while somebody else holds the row."""
        return await self.session.scalar(
            select(IndexJob)
            .where(IndexJob.id == job_id, IndexJob.leased_until == until)
            .with_for_update(skip_locked=not wait)
        )

    async def release(self, job: IndexJob, *, text_changed: bool) -> None:
        """Not written, so unleased, the attempt given back. Its text changed: it rests
        from now on, an urgent job too (what made it urgent waits no longer than a text
        does), `queued_at` kept, so the longest rest counts from the first change
        (RC11-2). Else busy: due again in a moment, as urgent as it was."""
        now, soon = func.now(), func.now() + BUSY
        queued: ColumnElement[datetime]
        due: ColumnElement[datetime]
        if text_changed:
            limit = IndexJob.queued_at + LONGEST_REST
            queued = func.least(IndexJob.queued_at, now)
            due = case((limit > now, func.least(limit, now + REST)), else_=now + REST)
        else:
            queued = case((IndexJob.urgent(), soon), else_=IndexJob.queued_at)
            due = soon
        await self.session.execute(
            update(IndexJob)
            .where(IndexJob.id == job.id)
            .values(leased_until=None, attempts=_ONE_BACK, queued_at=queued, due_at=due)
            .execution_options(synchronize_session=False)
        )

    async def failed(self, job: IndexJob, now: datetime) -> str:
        """The attempt counted at the claim failed; the job is ours; the outcome. A
        generation being built gives the source up at the third failure: the job stays,
        so `indexer.settle` knows. One in use tries again after 1 and 2 minutes, then
        hourly (a fault that passes loses no source), and drops it after `TRIES_IN_USE`."""
        job.leased_until = None
        state = await self.session.scalar(
            select(EmbeddingIndex.state).where(EmbeddingIndex.id == job.index_id)
        )
        if state == IndexState.BUILDING and job.attempts >= MAX_ATTEMPTS:
            return "failed"
        if job.attempts >= TRIES_IN_USE:
            source = {"source_type": str(job.source_type), "source_id": str(job.source_id)}
            logger.error("index.source_dropped", extra=source)
            await self.done(job)
            return "failed"
        quick = job.attempts < MAX_ATTEMPTS
        due_at = now + (RETRY * 2 ** max(job.attempts - 1, 0) if quick else LONGEST_RETRY)
        if job.due_at <= job.queued_at:  # still urgent: no change of the text delays it
            job.queued_at = due_at
        job.due_at = due_at
        return "retried"

    async def done(self, job: IndexJob) -> None:
        await self.session.execute(delete(IndexJob).where(IndexJob.id == job.id))
        await self.session.execute(
            update(EmbeddingIndex)
            .where(EmbeddingIndex.id == job.index_id, EmbeddingIndex.state == IndexState.BUILDING)
            .values(jobs_done=func.least(EmbeddingIndex.jobs_done + 1, EmbeddingIndex.jobs_total))
        )

    async def hold_generation(self, index_id: uuid.UUID) -> bool:
        """Whether the generation is still in use or being built; its row then held
        against a switch (`FOR NO KEY UPDATE`, as `done` counts on it)."""
        found = await self.session.scalar(
            select(EmbeddingIndex.id)
            .where(EmbeddingIndex.id == index_id, EmbeddingIndex.state != IndexState.RETIRED)
            .with_for_update(key_share=True)
        )
        return found is not None

    # chunks

    async def stands(self, job: ToIndex, version: int) -> bool:
        """Whether the source's chunks are there at this version of its text (they are
        written all at once)."""
        return bool(
            await self.session.scalar(
                select(
                    exists().where(
                        SearchChunk.index_id == job.index_id,
                        SearchChunk.source_type == job.source_type.value,
                        SearchChunk.source_id == job.source_id,
                        SearchChunk.source_version == version,
                    )
                )
            )
        )

    async def replace_chunks(
        self,
        job: ToIndex,
        version: int,
        pieces: list[tuple[str, list[float]]],
    ) -> None:
        await self.session.execute(
            delete(SearchChunk).where(
                SearchChunk.index_id == job.index_id,
                SearchChunk.source_type == job.source_type.value,
                SearchChunk.source_id == job.source_id,
            )
        )
        if pieces:
            await self.session.execute(
                insert(SearchChunk),
                [
                    {
                        "org_id": job.org_id,
                        "index_id": job.index_id,
                        "source_type": job.source_type.value,
                        "source_id": job.source_id,
                        "source_version": version,
                        "ordinal": ordinal,
                        "text": text,
                        "embedding": vector,
                    }
                    for ordinal, (text, vector) in enumerate(pieces)
                ],
            )
