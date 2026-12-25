"""SQL of the semantic index's generations (plan M5 rest decision 15, task 11): begun,
seeded, held, switched and swept. Every statement but the worker's `unsettled` and
`retired` and the API start's `any_ready` names the organisation.

Locks (review M5 RA11-3, RA11-4, RA11-6): whoever begins or switches generations holds
them all `FOR UPDATE`, in their order, and waits for nothing else while it does (`lock`;
for a new one after the advisory lock, `lock_to_start`); a writer's trigger and the index
loop's write hold those not retired `FOR KEY SHARE` in the same order (`herd_index_open`,
`IndexRepository.hold_generation`).
"""

import uuid
from datetime import datetime

from sqlalchemy import delete, exists, func, literal, or_, select, update
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.exc import DBAPIError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db_errors import is_timeout
from app.core.errors import Conflict
from app.core.repository import advisory_xact_lock, limit_time, locked_batch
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
# What keeps a generation building: an urgent job (every seeded one) or one a worker has.
# A changed text at rest does not (RC11-1): somebody is always writing somewhere, and it
# is worked in the ready generation as it would be in the one before. Nor does a source
# given up (MC5-1): it counts below.
OPEN = (IndexJob.urgent() & ~IndexJob.given_up()) | IndexJob.leased_until.is_not(None)
ANY_OPEN = exists().where(IndexJob.index_id == EmbeddingIndex.id, OPEN)
GIVEN_UP = (
    select(func.count())
    .where(IndexJob.index_id == EmbeddingIndex.id, IndexJob.given_up())
    .correlate(EmbeddingIndex)
    .scalar_subquery()
)
# The sources that got in: one that AI may not read, or without a text, has no chunk.
GOT_IN = (
    select(func.count())
    .where(SearchChunk.index_id == EmbeddingIndex.id, SearchChunk.ordinal == 0)
    .correlate(EmbeddingIndex)
    .scalar_subquery()
)
# Worked to its end, and good enough to be used: every source got in, or all but one or
# one in a hundred of those AI may read (tried again once it is in use), and never nothing
# at all.
BUILT = ~ANY_OPEN & or_(
    GIVEN_UP == 0,
    (GOT_IN > 0) & (GIVEN_UP <= func.greatest(1, (GOT_IN + GIVEN_UP) // 100)),
)
# Worked to its end and not good enough: it stays as it is until a source given up
# changes or somebody starts anew.
FAILED = (EmbeddingIndex.state == IndexState.BUILDING) & ~ANY_OPEN & ~BUILT

BUSY = "embedding_index.busy"
STATEMENT_MS = 60_000


def _first_key(org_id: uuid.UUID) -> str:
    return f"herd.index.first:{org_id}"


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

    async def ready(self, org_id: uuid.UUID, model: str) -> uuid.UUID | None:
        """The generation a search reads: in use and built by `model`."""
        found: uuid.UUID | None = await self.session.scalar(
            select(EmbeddingIndex.id).where(
                EmbeddingIndex.org_id == org_id,
                EmbeddingIndex.state == IndexState.READY,
                EmbeddingIndex.model == model,
            )
        )
        return found

    async def any_ready(self, model: str) -> bool:
        """Whether any organisation searches with a generation of `model` (a process's
        start, `near.warm`: the one question here across organisations)."""
        ready = exists().where(
            EmbeddingIndex.state == IndexState.READY, EmbeddingIndex.model == model
        )
        return bool(await self.session.scalar(select(ready)))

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

    async def try_first(self, org_id: uuid.UUID) -> bool:
        """The lock under which an organisation's first generation begins, unless a
        writer that saw none is still open (`herd_index_open` takes it shared)."""
        key = func.hashtextextended(_first_key(org_id), 0)
        return bool(await self.session.scalar(select(func.pg_try_advisory_xact_lock(key))))

    async def lock_to_start(self, org_id: uuid.UUID, wait_ms: int) -> list[EmbeddingIndex]:
        """As `lock`, for a new generation: first the lock of `try_first`, so a second
        press reads what the first one made and an organisation without a generation is
        seeded beside no open writer (RC11-4). Each wait ends after `wait_ms`: 409
        `embedding_index.busy` (RC11-5); the transaction is then of no more use."""
        try:
            await limit_time(self.session, wait_ms, STATEMENT_MS)
            await advisory_xact_lock(self.session, _first_key(org_id))
            return await self.lock(org_id)
        except DBAPIError as exc:
            if not is_timeout(exc):
                raise
            raise Conflict(code=BUSY) from exc

    async def orgs_without(self, limit: int) -> list[uuid.UUID]:
        rows = await self.session.scalars(
            select(Organization.id)
            .where(~exists().where(EmbeddingIndex.org_id == Organization.id))
            .order_by(Organization.id)
            .limit(limit)
        )
        return list(rows)

    async def orgs_behind(
        self, model: str, earlier: tuple[str, ...], limit: int
    ) -> list[uuid.UUID]:
        """Organisations whose index a model of `earlier` built, with none of `model`."""
        live = exists().where(EmbeddingIndex.org_id == Organization.id, LIVE)
        rows = await self.session.scalars(
            select(Organization.id)
            .where(
                live.where(EmbeddingIndex.model.in_(earlier)),
                ~live.where(EmbeddingIndex.model == model),
            )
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

    async def built(self, index_id: uuid.UUID) -> bool:
        return bool(await self.session.scalar(select(BUILT).where(EmbeddingIndex.id == index_id)))

    async def failures(self, org_id: uuid.UUID) -> dict[uuid.UUID, tuple[int, bool]]:
        """By live generation: how many sources failed `MAX_ATTEMPTS` times and wait
        still, and whether the generation failed for them."""
        rows = await self.session.execute(
            select(EmbeddingIndex.id, GIVEN_UP, FAILED).where(EmbeddingIndex.org_id == org_id, LIVE)
        )
        return {row[0]: (int(row[1] or 0), bool(row[2])) for row in rows}

    async def try_again(self, index_id: uuid.UUID, now: datetime) -> int:
        """The sources given up due now, for a generation just taken into use; how many."""
        made = await self.session.execute(
            update(IndexJob)
            .where(IndexJob.index_id == index_id, IndexJob.given_up())
            .values(queued_at=now, due_at=now)
            .execution_options(synchronize_session=False)
        )
        return int(made.rowcount or 0)  # type: ignore[attr-defined]

    async def unsettled(self, model: str) -> list[EmbeddingIndex]:
        """The model's generations built to their end, of every organisation."""
        rows = await self.session.scalars(
            select(EmbeddingIndex)
            .where(
                EmbeddingIndex.state == IndexState.BUILDING,
                EmbeddingIndex.model == model,
                BUILT,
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
