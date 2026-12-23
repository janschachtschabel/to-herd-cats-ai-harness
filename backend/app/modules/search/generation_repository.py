"""SQL of the semantic index's generations (plan M5 rest decision 15, task 11): begun,
seeded, held, switched and swept. Every statement but the worker's `unsettled` and
`retired` names the organisation.

Locks (review M5 RA11-3, RA11-4, RA11-6): whoever begins or switches generations holds
them all `FOR UPDATE`, in their order, and waits for nothing else while it does
(`lock`); a writer's trigger and the index loop's write hold those not retired `FOR KEY
SHARE` in the same order (`herd_index_open`, `hold`).
"""

import uuid
from datetime import datetime

from sqlalchemy import delete, exists, func, literal, select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.repository import locked_batch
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
from app.modules.wiki.models import Page

LIVE = EmbeddingIndex.state != IndexState.RETIRED


class GenerationRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def live(self, org_id: uuid.UUID) -> list[EmbeddingIndex]:
        """The generation in use and the one being built."""
        rows = await self.session.scalars(
            select(EmbeddingIndex)
            .where(EmbeddingIndex.org_id == org_id, LIVE)
            .order_by(EmbeddingIndex.generation)
        )
        return list(rows)

    async def lock(self, org_id: uuid.UUID) -> list[EmbeddingIndex]:
        """All of them, retired ones too, as committed now and locked."""
        rows = await self.session.scalars(
            select(EmbeddingIndex)
            .where(EmbeddingIndex.org_id == org_id)
            .order_by(EmbeddingIndex.generation)
            .with_for_update()
            .execution_options(populate_existing=True)
        )
        return list(rows)

    async def hold(self, org_id: uuid.UUID) -> set[uuid.UUID]:
        """The ids of those not retired, held `FOR KEY SHARE` until the transaction
        ends, as a writer's trigger holds them."""
        rows = await self.session.scalars(
            select(EmbeddingIndex.id)
            .where(EmbeddingIndex.org_id == org_id, LIVE)
            .order_by(EmbeddingIndex.generation)
            .with_for_update(read=True, key_share=True)
        )
        return set(rows)

    async def try_first(self, org_id: uuid.UUID) -> bool:
        """The lock under which an organisation's first generation begins, unless a
        writer that saw none is still open (`herd_index_open` takes it shared)."""
        key = func.hashtextextended(f"herd.index.first:{org_id}", 0)
        return bool(await self.session.scalar(select(func.pg_try_advisory_xact_lock(key))))

    async def orgs_without(self, limit: int) -> list[uuid.UUID]:
        rows = await self.session.scalars(
            select(Organization.id)
            .where(~exists().where(EmbeddingIndex.org_id == Organization.id))
            .order_by(Organization.id)
            .limit(limit)
        )
        return list(rows)

    async def add(
        self, org_id: uuid.UUID, generation: int, model: str, now: datetime
    ) -> EmbeddingIndex:
        row = EmbeddingIndex(
            org_id=org_id,
            generation=generation,
            model=model,
            state=IndexState.BUILDING,
            created_at=now,
        )
        self.session.add(row)
        await self.session.flush()
        return row

    async def seed(self, index: EmbeddingIndex, now: datetime) -> int:
        """An urgent job for every source of the organisation; how many."""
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
        columns = ["id", "org_id", "index_id", "source_type", "source_id", "queued_at", "due_at"]
        made = await self.session.execute(
            pg_insert(IndexJob)
            .from_select(
                columns,
                select(
                    func.gen_random_uuid(),
                    literal(org),
                    literal(index.id),
                    kind,
                    source,
                    literal(now),
                    literal(now),
                ),
            )
            .on_conflict_do_nothing()
        )
        count = int(made.rowcount or 0)  # type: ignore[attr-defined]
        index.jobs_total = count
        return count

    async def has_jobs(self, index_id: uuid.UUID) -> bool:
        return bool(
            await self.session.scalar(select(exists().where(IndexJob.index_id == index_id)))
        )

    async def unsettled(self, model: str) -> list[EmbeddingIndex]:
        """The model's building generations without a job, of every organisation."""
        rows = await self.session.scalars(
            select(EmbeddingIndex)
            .where(
                EmbeddingIndex.state == IndexState.BUILDING,
                EmbeddingIndex.model == model,
                ~exists().where(IndexJob.index_id == EmbeddingIndex.id),
            )
            .order_by(EmbeddingIndex.id)
        )
        return list(rows)

    async def retired(self) -> list[uuid.UUID]:
        rows = await self.session.scalars(
            select(EmbeddingIndex.id)
            .where(EmbeddingIndex.state == IndexState.RETIRED)
            .order_by(EmbeddingIndex.id)
        )
        return list(rows)

    async def drop_batch(self, index_id: uuid.UUID, limit: int) -> int:
        """At most `limit` chunks (then jobs) of a retired generation deleted; how many.
        Rows somebody holds are left for the next batch: this never waits."""
        for model in (SearchChunk, IndexJob):
            batch = locked_batch(
                select(model.id)
                .where(model.index_id == index_id)
                .limit(limit)
                .with_for_update(skip_locked=True),
                "gone",
            )
            made = await self.session.execute(
                delete(model)
                .where(model.id.in_(select(batch.c.id)))
                .execution_options(synchronize_session=False)
            )
            if count := int(made.rowcount or 0):  # type: ignore[attr-defined]
                return count
        return 0

    async def drop_empty(self, index_id: uuid.UUID) -> bool:
        """The retired generation itself, once nothing of it is left."""
        made = await self.session.execute(
            delete(EmbeddingIndex)
            .where(
                EmbeddingIndex.id == index_id,
                ~exists().where(SearchChunk.index_id == EmbeddingIndex.id),
                ~exists().where(IndexJob.index_id == EmbeddingIndex.id),
            )
            .execution_options(synchronize_session=False)
        )
        return bool(made.rowcount)  # type: ignore[attr-defined]
