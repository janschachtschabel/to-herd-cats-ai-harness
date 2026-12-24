"""The SQL of attachments' conversions (plan M5 rest, task 3): a row made with its
attachment, the states of a page's list in one query, what the worker's loop copies
before it converts (`to_convert`), the row locked for its outcome, the backfill of
older attachments and the gauges' counts (across every organisation: the worker acts
for none; never a row's text)."""

import uuid
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import case, func, literal, or_, select, text, true
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import undefer

from app.modules.ai.models import AiPolicy
from app.modules.conversion.lanes import DOCLING_TYPES, Lane
from app.modules.spaces.models import Space
from app.modules.wiki.conversion_models import AttachmentConversion, ConversionState
from app.modules.wiki.models import Attachment, Page


@dataclass(frozen=True, slots=True)
class ToConvert:
    """What a conversion reads, copied in a short transaction (plain values)."""

    storage_key: str
    mime: str
    size: int


class ConversionRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def add(self, row: AttachmentConversion) -> None:
        self.session.add(row)
        await self.session.flush()

    async def of_attachments(
        self, attachment_ids: Sequence[uuid.UUID]
    ) -> Mapping[uuid.UUID, AttachmentConversion]:
        """The rows of these attachments (without their text), in one query."""
        if not attachment_ids:
            return {}
        rows = await self.session.scalars(
            select(AttachmentConversion).where(
                AttachmentConversion.attachment_id.in_(list(attachment_ids))
            )
        )
        return {row.attachment_id: row for row in rows}

    async def source_locked(self, attachment_id: uuid.UUID) -> bool:
        """Whether AI may not read the file where it is, as committed now: the file or
        its page locked for AI, or its space's policy `none` (review M5 RA4-4)."""
        stmt = (
            select(
                or_(
                    Attachment.no_ai,
                    Page.no_ai,
                    Space.ai_policy == AiPolicy.NONE.value,
                )
            )
            .select_from(Attachment)
            .join(Page, Page.id == Attachment.page_id)
            .join(Space, Space.id == Attachment.space_id)
            .where(Attachment.id == attachment_id)
        )
        return bool(await self.session.scalar(stmt))

    async def get(
        self, attachment_id: uuid.UUID, *, lock: bool = False, text: bool = False
    ) -> AttachmentConversion | None:
        """The row; with `text`, its Markdown loaded too (the preview, a page made of it)."""
        stmt = select(AttachmentConversion).where(
            AttachmentConversion.attachment_id == attachment_id
        )
        if text:
            stmt = stmt.options(undefer(AttachmentConversion.markdown)).execution_options(
                populate_existing=True
            )
        if lock:
            stmt = stmt.with_for_update().execution_options(populate_existing=True)
        found: AttachmentConversion | None = await self.session.scalar(stmt)
        return found

    async def to_convert(
        self, attachment_id: uuid.UUID, until: datetime, version: int
    ) -> ToConvert | None:
        """The attachment's file, only while the row is still leased to `until` at
        `version` (nothing for a row changed or taken over since the claim)."""
        row = (
            await self.session.execute(
                select(Attachment.storage_key, Attachment.mime, Attachment.size)
                .join(AttachmentConversion, AttachmentConversion.attachment_id == Attachment.id)
                .where(
                    Attachment.id == attachment_id,
                    AttachmentConversion.leased_until == until,
                    AttachmentConversion.version == version,
                    AttachmentConversion.state == ConversionState.QUEUED.value,
                )
            )
        ).one_or_none()
        return None if row is None else ToConvert(row[0], row[1], int(row[2]))

    async def backfill(
        self, mimes: Sequence[str], now: datetime, limit: int, *, after: uuid.UUID | None = None
    ) -> list[uuid.UUID]:
        """Rows for at most `limit` attachments of these types that have none, by id
        from after `after` on, due at `now`; the ids made, in order. Each attachment is
        read `FOR KEY SHARE` (review M5 RA3-5): one being deleted meanwhile is waited
        for and passed over, never a foreign-key error of the whole batch. Each row is of
        its type's lane."""
        lane = case(
            (Attachment.mime.in_(sorted(DOCLING_TYPES)), Lane.DOCLING.value),
            else_=Lane.TEXT.value,
        )
        missing = (
            select(
                Attachment.id,
                Attachment.org_id,
                lane,
                literal(ConversionState.QUEUED.value),
                literal(now),
            )
            .where(
                Attachment.mime.in_(list(mimes)),
                true() if after is None else Attachment.id > after,
                ~select(AttachmentConversion.attachment_id)
                .where(AttachmentConversion.attachment_id == Attachment.id)
                .exists(),
            )
            .order_by(Attachment.id)
            .limit(limit)
            .with_for_update(read=True, key_share=True, of=Attachment)
        )
        stmt = (
            insert(AttachmentConversion)
            .from_select(["attachment_id", "org_id", "lane", "state", "next_attempt_at"], missing)
            .on_conflict_do_nothing()
            .returning(AttachmentConversion.attachment_id)
        )
        return sorted((await self.session.scalars(stmt)).all())

    async def search_bytes(self, attachment_id: uuid.UUID) -> int:
        """The size of the row's `search_tsv` as PostgreSQL holds it against its bound of
        1 MiB (`MAXSTRPOS`: each lexeme padded to an even length, two bytes a position
        and two for their count), review M5 MA5-5."""
        found = await self.session.scalar(
            text(
                "SELECT coalesce(sum((octet_length(lexeme) + 1) / 2 * 2"
                " + coalesce(array_length(positions, 1) * 2 + 2, 0)), 0)"
                " FROM attachment_conversion, unnest(search_tsv)"
                " WHERE attachment_id = :id"
            ),
            {"id": attachment_id},
        )
        return int(found or 0)

    async def backlog(self, lane: Lane = Lane.TEXT) -> int:
        """The lane's queued rows."""
        count = await self.session.scalar(
            select(func.count()).where(
                AttachmentConversion.state == ConversionState.QUEUED.value,
                AttachmentConversion.lane == lane.value,
            )
        )
        return int(count or 0)

    async def oldest_due(self, now: datetime, lane: Lane = Lane.TEXT) -> datetime | None:
        """When the lane's longest waiting row came due that a loop could claim now (due, no
        lease running: as `lease_repository.claim` asks)."""
        found: datetime | None = await self.session.scalar(
            select(func.min(AttachmentConversion.next_attempt_at)).where(
                AttachmentConversion.due(now),
                AttachmentConversion.lane == lane.value,
                or_(
                    AttachmentConversion.leased_until.is_(None),
                    AttachmentConversion.leased_until <= now,
                ),
            )
        )
        return found
