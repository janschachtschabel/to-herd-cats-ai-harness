"""Fixtures of the conversion of attachments (plan M5 rest, task 3): `uploaded` puts a
file on a page through the upload route; `conversion_of` reads its row as committed or
flushed now (None without one)."""

import uuid
from typing import Any

from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.wiki.conversion_models import AttachmentConversion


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
        .where(AttachmentConversion.attachment_id == uuid.UUID(str(attachment_id)))
        .execution_options(populate_existing=True)
    )
    return found
