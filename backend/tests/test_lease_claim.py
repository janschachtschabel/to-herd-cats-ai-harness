"""The claim every lease loop shares (`calendars/lease_repository.claim`) takes at most
`limit` rows also where the planner expects an empty table (re-check of M5 rest Task 11,
RC11-3). Tables of work are empty most of the time, so their statistics say so."""

from datetime import timedelta

import pytest
from sqlalchemy import func, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.models_base import utcnow
from app.modules.calendars.lease_repository import claim
from app.modules.wiki.conversion_models import AttachmentConversion
from tests.factories_conversion import uploaded
from tests.factories_wiki import Wiki, new_page


@pytest.mark.parametrize("limit", [2, 4])
async def test_a_claim_leases_no_more_than_its_limit_where_the_table_seems_empty(
    wiki: Wiki, session: AsyncSession, limit: int
) -> None:
    await session.execute(text("ANALYZE attachment_conversion"))
    page = await new_page(wiki.editor, wiki.space_id, "Dateien")
    for i in range(9):
        await uploaded(wiki.editor, page, f"{i}.txt", b"Text %d" % i)
    found = await claim(
        session,
        AttachmentConversion,
        now=utcnow() + timedelta(hours=1),
        lease=timedelta(minutes=10),
        limit=limit,
    )
    leased = await session.scalar(
        select(func.count())
        .select_from(AttachmentConversion)
        .where(AttachmentConversion.leased_until.is_not(None))
    )
    assert (len(found), leased) == (limit, limit)
