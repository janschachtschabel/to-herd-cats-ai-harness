"""Fixtures of the conversion of attachments (plan M5 rest, task 3): `uploaded` puts a
file on a page through the upload route; `conversion_of` reads its row as committed or
flushed now (None without one)."""

import uuid
from typing import Any

from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import undefer

from app.core.models_base import utcnow
from app.modules.wiki.conversion_models import AttachmentConversion, ConversionState


async def uploaded(
    client: AsyncClient, page: dict[str, Any], filename: str, data: bytes
) -> dict[str, Any]:
    r = await client.post(
        f"/api/pages/{page['id']}/attachments",
        params={"filename": filename},
        content=data,
        headers={"Content-Type": "application/octet-stream"},
    )
    assert r.status_code == 201, r.text
    body: dict[str, Any] = r.json()
    return body


async def conversion_of(
    session: AsyncSession, attachment_id: str | uuid.UUID
) -> AttachmentConversion | None:
    found: AttachmentConversion | None = await session.scalar(
        select(AttachmentConversion)
        .options(undefer(AttachmentConversion.markdown))
        .where(AttachmentConversion.attachment_id == uuid.UUID(str(attachment_id)))
        .execution_options(populate_existing=True)
    )
    return found


async def team_page(client: AsyncClient, name: str = "Dateien") -> dict[str, Any]:
    """A team space of the signed-in owner (`real_db`) with one page in it."""
    r = await client.post("/api/spaces", json={"name": name, "kind": "team"})
    assert r.status_code == 201, r.text
    r = await client.post(f"/api/spaces/{r.json()['id']}/pages", json={"title": name})
    assert r.status_code == 201, r.text
    page: dict[str, Any] = r.json()
    return page


async def converted(
    session: AsyncSession, attachment_id: str | uuid.UUID, text: str, *, truncated: bool = False
) -> AttachmentConversion:
    """The row of an uploaded file as the worker leaves it `done` (task 4's routes)."""
    row = await conversion_of(session, attachment_id)
    assert row is not None
    row.state, row.markdown, row.truncated = ConversionState.DONE, text, truncated
    row.search_chars, row.converted_at, row.version = len(text), utcnow(), row.version + 1
    await session.flush()
    return row


async def failed(
    session: AsyncSession, attachment_id: str | uuid.UUID, code: str = "conversion.unavailable"
) -> AttachmentConversion:
    """The row as a conversion that failed leaves it."""
    row = await conversion_of(session, attachment_id)
    assert row is not None
    row.state, row.error_code, row.attempts = ConversionState.FAILED, code, 5
    row.converted_at, row.version = utcnow(), row.version + 1
    await session.flush()
    return row
