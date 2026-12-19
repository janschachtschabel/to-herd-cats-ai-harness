"""SQL of the semantic index (plan M5 rest decision 15, task 11): generations, jobs,
the sources as indexing reads them and their chunks. Every statement names the
organisation."""

import uuid
from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import Select, and_, delete, func, insert, literal, select, update
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.ai.models import DataLocation
from app.modules.ai.policy_filters import ai_readable, ai_space_ids
from app.modules.orgs.models import Organization
from app.modules.search.chunk_models import (
    EmbeddingIndex,
    IndexJob,
    IndexState,
    SearchChunk,
    SourceType,
)
from app.modules.tickets.models import WorkItem
from app.modules.wiki.conversion_models import AttachmentConversion, ConversionState
from app.modules.wiki.models import Attachment, Page

LOCAL = DataLocation.LOCAL  # the model runs here (decision 15)


@dataclass(frozen=True)
class Source:
    """What a job reads: the text to cut (title first), the source's version, and
    whether it may be indexed (`eligible`: policy, lock, trash); None: gone."""

    title: str
    body: str
    version: int
    eligible: bool


@dataclass(frozen=True)
class ToIndex:
    org_id: uuid.UUID
    index_id: uuid.UUID
    source_type: SourceType
    source_id: uuid.UUID


class IndexRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    # generations

    async def generations(self, org_id: uuid.UUID) -> list[EmbeddingIndex]:
        rows = await self.session.scalars(
            select(EmbeddingIndex)
            .where(EmbeddingIndex.org_id == org_id)
            .order_by(EmbeddingIndex.generation)
        )
        return list(rows)

    async def lock_generations(self, org_id: uuid.UUID) -> list[EmbeddingIndex]:
        rows = await self.session.scalars(
            select(EmbeddingIndex)
            .where(EmbeddingIndex.org_id == org_id)
            .order_by(EmbeddingIndex.generation)
            .with_for_update()
        )
        return list(rows)

    async def orgs_without_index(self, limit: int) -> list[uuid.UUID]:
        rows = await self.session.scalars(
            select(Organization.id)
            .where(
                ~select(EmbeddingIndex.id).where(EmbeddingIndex.org_id == Organization.id).exists()
            )
            .order_by(Organization.id)
            .limit(limit)
        )
        return list(rows)

    async def add_generation(
        self, org_id: uuid.UUID, generation: int, model: str, dimension: int, now: datetime
    ) -> EmbeddingIndex:
        row = EmbeddingIndex(
            org_id=org_id,
            generation=generation,
            model=model,
            dimension=dimension,
            state=IndexState.BUILDING,
            created_at=now,
        )
        self.session.add(row)
        await self.session.flush()
        return row

    async def seed(self, index: EmbeddingIndex, now: datetime) -> int:
        """A job for every source of the organisation; how many."""
        org = index.org_id
        sources = (
            select(literal(SourceType.PAGE.value), Page.id)
            .where(Page.org_id == org, Page.trashed_at.is_(None))
            .union_all(
                select(literal(SourceType.TICKET.value), WorkItem.id).where(WorkItem.org_id == org),
                select(literal(SourceType.FILE.value), AttachmentConversion.attachment_id).where(
                    AttachmentConversion.org_id == org,
                    AttachmentConversion.state == ConversionState.DONE.value,
                ),
            )
            .subquery()
        )
        kind, source = sources.c
        made = await self.session.execute(
            pg_insert(IndexJob)
            .from_select(
                ["id", "org_id", "index_id", "source_type", "source_id", "due_at"],
                select(
                    func.gen_random_uuid(),
                    literal(org),
                    literal(index.id),
                    kind,
                    source,
                    literal(now),
                ),
            )
            .on_conflict_do_nothing()
        )
        count = int(made.rowcount or 0)  # type: ignore[attr-defined]
        index.jobs_total = count
        return count

    async def open_jobs(self, index_id: uuid.UUID) -> int:
        found = await self.session.scalar(
            select(func.count()).select_from(IndexJob).where(IndexJob.index_id == index_id)
        )
        return int(found or 0)

    async def forget_source(self, job: ToIndex) -> None:
        await self.replace_chunks(job, 0, [])

    async def drop(self, index: EmbeddingIndex) -> None:
        await self.session.execute(delete(EmbeddingIndex).where(EmbeddingIndex.id == index.id))

    # jobs

    async def backlog(self) -> int:
        """Jobs waiting, of every organisation (the worker's gauge)."""
        return int(await self.session.scalar(select(func.count()).select_from(IndexJob)) or 0)

    async def oldest_due(self, now: datetime) -> datetime | None:
        """The due time of the longest waiting job no lease holds (every organisation)."""
        return await self.session.scalar(
            select(func.min(IndexJob.due_at)).where(
                IndexJob.due_at <= now,
                (IndexJob.leased_until.is_(None)) | (IndexJob.leased_until <= now),
            )
        )

    async def job(self, job_id: uuid.UUID, until: datetime, version: int) -> ToIndex | None:
        """The claimed job, still at its lease and version."""
        row = (
            await self.session.execute(
                select(
                    IndexJob.org_id, IndexJob.index_id, IndexJob.source_type, IndexJob.source_id
                ).where(
                    IndexJob.id == job_id,
                    IndexJob.leased_until == until,
                    IndexJob.version == version,
                )
            )
        ).one_or_none()
        return None if row is None else ToIndex(row[0], row[1], SourceType(row[2]), row[3])

    async def held_job(self, job_id: uuid.UUID, until: datetime) -> IndexJob | None:
        return await self.session.scalar(
            select(IndexJob)
            .where(IndexJob.id == job_id, IndexJob.leased_until == until)
            .with_for_update()
        )

    async def release(self, job: IndexJob) -> None:
        """Changed since it was read: due again at once, unleased."""
        job.leased_until = None

    async def failed(self, job: IndexJob, due_at: datetime) -> None:
        job.attempts += 1
        job.leased_until = None
        job.due_at = due_at

    async def done(self, job: IndexJob) -> None:
        await self.session.execute(delete(IndexJob).where(IndexJob.id == job.id))
        await self.session.execute(
            update(EmbeddingIndex)
            .where(EmbeddingIndex.id == job.index_id, EmbeddingIndex.state == IndexState.BUILDING)
            .values(jobs_done=func.least(EmbeddingIndex.jobs_done + 1, EmbeddingIndex.jobs_total))
        )

    # sources

    async def source(
        self, org_id: uuid.UUID, kind: SourceType, source_id: uuid.UUID
    ) -> Source | None:
        stmt: Select[str, str | None, int, bool]
        if kind is SourceType.PAGE:
            stmt = select(
                Page.title,
                Page.content_md,
                Page.version,
                and_(Page.trashed_at.is_(None), ai_readable(Page, org_id, LOCAL)),
            ).where(Page.org_id == org_id, Page.id == source_id)
        elif kind is SourceType.TICKET:
            stmt = select(
                WorkItem.title,
                WorkItem.description_md,
                WorkItem.version,
                WorkItem.space_id.in_(ai_space_ids(org_id, LOCAL)),
            ).where(WorkItem.org_id == org_id, WorkItem.id == source_id)
        else:
            live_pages = select(Page.id).where(Page.org_id == org_id, Page.trashed_at.is_(None))
            stmt = (
                select(
                    Attachment.filename,
                    AttachmentConversion.markdown,
                    AttachmentConversion.version,
                    and_(
                        AttachmentConversion.state == ConversionState.DONE.value,
                        ai_readable(Attachment, org_id, LOCAL),
                        Attachment.page_id.in_(live_pages),
                    ),
                )
                .join(Attachment, Attachment.id == AttachmentConversion.attachment_id)
                .where(AttachmentConversion.org_id == org_id, Attachment.id == source_id)
            )
        row = (await self.session.execute(stmt)).one_or_none()
        if row is None:
            return None
        return Source(row[0], row[1] or "", row[2], bool(row[3]))

    async def source_version(
        self, org_id: uuid.UUID, kind: SourceType, source_id: uuid.UUID
    ) -> int | None:
        """The source's version now, its row held (`FOR SHARE`) against a change until
        the chunks are written: taken before the job, the order of every writer (the
        source's row, then its job by the trigger)."""
        if kind is SourceType.PAGE:
            stmt = select(Page.version).where(Page.org_id == org_id, Page.id == source_id)
        elif kind is SourceType.TICKET:
            stmt = select(WorkItem.version).where(
                WorkItem.org_id == org_id, WorkItem.id == source_id
            )
        else:
            stmt = select(AttachmentConversion.version).where(
                AttachmentConversion.org_id == org_id,
                AttachmentConversion.attachment_id == source_id,
            )
        return await self.session.scalar(stmt.with_for_update(read=True))

    # chunks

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
