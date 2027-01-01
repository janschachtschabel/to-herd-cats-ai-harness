"""Calling the tools that make files as the host does: what `ahead` makes first, then the
call in its transaction."""

import io
import uuid
import zipfile
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from dataclasses import replace
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.storage import get_storage
from app.modules.agents.toolbox.base import ToolContext
from app.modules.agents.toolbox.catalog import CATALOG
from app.modules.wiki.models import Attachment
from app.runtime.loop import ToolResult

LETTER = {"title": "Angebot", "content_md": "# Angebot\n\nGuten Tag, **Kern** kostet 5 €."}
SHEET: dict[str, Any] = {
    "title": "Kosten",
    "sheets": [
        {
            "name": "Kosten",
            "columns": [{"title": "Was"}, {"title": "Preis", "format": "eur", "total": True}],
            "rows": [["Stuhl", 40], ["Tisch", "=B2*3"]],
            "total_label": "Summe",
        }
    ],
}


async def make(ctx: ToolContext, tool: str = "create_document", **args: Any) -> ToolResult:
    spec = CATALOG[tool]
    parsed = spec.args.model_validate((LETTER if tool == "create_document" else SHEET) | args)

    @asynccontextmanager
    async def units() -> AsyncIterator[AsyncSession]:
        yield ctx.session

    assert spec.ahead is not None
    made = await spec.ahead(units, ctx.run.org_id, ctx.run.user_id, parsed)
    result = await spec.run(replace(ctx, ahead=made), parsed)
    assert isinstance(result, ToolResult)
    return result


async def files(session: AsyncSession, page_id: uuid.UUID | None = None) -> list[Attachment]:
    stmt = select(Attachment).order_by(Attachment.id)
    if page_id is not None:
        stmt = stmt.where(Attachment.page_id == page_id)
    return list((await session.scalars(stmt)).all())


async def part(file: Attachment, name: str) -> str:
    """One part of a stored Office file, as text."""
    chunks = [chunk async for chunk in await get_storage().open(file.storage_key)]
    with zipfile.ZipFile(io.BytesIO(b"".join(chunks))) as package:
        return package.read(name).decode()
