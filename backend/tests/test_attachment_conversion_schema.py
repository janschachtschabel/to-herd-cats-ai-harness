"""The table of a file's conversion (plan M5 rest, decision 4, task 3): its checks
(Markdown only when done, a code only when failed, attempts never below 0), its
generated search column, and that it goes with its attachment, also when the page is
purged; the migration only expands after the release."""

import uuid
from typing import Any

import pytest
from sqlalchemy import select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.retention import RETENTION, Keep
from app.modules.wiki.conversion_models import AttachmentConversion, ConversionState
from scripts.check_migrations import check
from tests.factories_conversion import uploaded
from tests.factories_wiki import Wiki, new_page


async def _row(session: AsyncSession, attachment_id: str) -> AttachmentConversion | None:
    found: AttachmentConversion | None = await session.scalar(
        select(AttachmentConversion).where(
            AttachmentConversion.attachment_id == uuid.UUID(attachment_id)
        )
    )
    return found


async def _refused(session: AsyncSession, sql: str, **values: Any) -> None:
    with pytest.raises(IntegrityError):
        async with session.begin_nested():
            await session.execute(text(sql), values)


async def test_the_checks_hold_markdown_to_done_and_a_code_to_failed(
    wiki: Wiki, session: AsyncSession
) -> None:
    page = await new_page(wiki.editor, wiki.space_id, "Notizen")
    body = await uploaded(wiki.editor, page, "lies.txt", b"Hallo Welt\n")
    where = "WHERE attachment_id = :id"
    one = {"id": uuid.UUID(body["id"])}
    await _refused(
        session, f"UPDATE attachment_conversion SET markdown = 'x' {where}", **one
    )  # queued with text
    await _refused(
        session, f"UPDATE attachment_conversion SET state = 'done' {where}", **one
    )  # done without text
    await _refused(
        session, f"UPDATE attachment_conversion SET state = 'failed' {where}", **one
    )  # failed without a code
    await _refused(
        session, f"UPDATE attachment_conversion SET error_code = 'conversion.empty' {where}", **one
    )  # a code while queued
    await _refused(session, f"UPDATE attachment_conversion SET attempts = -1 {where}", **one)
    await _refused(session, f"UPDATE attachment_conversion SET search_chars = -1 {where}", **one)
    await _refused(session, f"UPDATE attachment_conversion SET state = 'other' {where}", **one)
    await session.execute(
        text(
            f"UPDATE attachment_conversion SET state = 'done', markdown = 'Wort', search_chars = 4 {where}"
        ),
        one,
    )
    matched = await session.scalar(
        text(
            "SELECT search_tsv @@ plainto_tsquery('simple', 'wort') FROM attachment_conversion"
            f" {where}"
        ),
        one,
    )
    assert matched is True


async def test_the_row_goes_with_its_attachment_and_its_page(
    wiki: Wiki, session: AsyncSession
) -> None:
    page = await new_page(wiki.editor, wiki.space_id, "Notizen")
    kept = await uploaded(wiki.editor, page, "a.txt", b"eins\n")
    gone = await uploaded(wiki.editor, page, "b.txt", b"zwei\n")
    assert (await _row(session, gone["id"])) is not None
    r = await wiki.editor.delete(f"/api/attachments/{gone['id']}")
    assert r.status_code == 204, r.text
    assert (await _row(session, gone["id"])) is None
    fresh = (await wiki.editor.get(f"/api/pages/{page['id']}")).json()
    r = await wiki.moderator.post(
        f"/api/pages/{page['id']}/trash", json={"version": fresh["version"]}
    )
    assert r.status_code == 204, r.text
    assert (await wiki.admin.delete(f"/api/pages/{page['id']}")).status_code == 204
    assert (await _row(session, kept["id"])) is None


def test_the_table_is_kept_with_its_attachment() -> None:
    assert isinstance(RETENTION["attachment_conversion"], Keep)


def test_the_migration_only_expands() -> None:
    from pathlib import Path

    versions = Path(__file__).resolve().parents[1] / "alembic" / "versions"
    released = (versions.parent / "RELEASED").read_text().strip()
    assert check(versions, released) == []


def test_the_states_are_three() -> None:
    assert {s.value for s in ConversionState} == {"queued", "done", "failed"}
