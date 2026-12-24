"""Attachments get their conversion row (plan M5 rest, decisions 2, 4, 5 and 8, task
3): an upload or an import of plain text, Markdown, CSV or HTML is queued in the same
transaction; any other type gets none; the list names each attachment's state in the
query that loads the states; "Neu umwandeln" (the service; the route is task 4's)
queues a failed one again at its version."""

import io
import uuid
import zipfile
from typing import Any

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.errors import Conflict, NotFound
from app.core.models_base import utcnow
from app.modules.users.models import User
from app.modules.wiki.conversion_models import AttachmentConversion, ConversionState
from app.modules.wiki.conversions import ConversionService
from tests.factories_calendar import actor_of
from tests.factories_conversion import conversion_of, uploaded
from tests.factories_overlays import sent
from tests.factories_wiki import Wiki, new_page

PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 64
TEXTS = {
    "lies.txt": (b"Hallo Welt\n", "text/plain"),
    "notiz.md": (b"# Titel\n\nText\n", "text/markdown"),
    "bericht.csv": (b"Name,Preis\nApfel,3\n", "text/csv"),
    "seite.html": (b"<!doctype html><html><body><p>Hallo</p></body></html>", "text/html"),
}


@pytest.mark.parametrize("name", sorted(TEXTS))
async def test_an_upload_of_a_text_type_is_queued(
    wiki: Wiki, session: AsyncSession, name: str
) -> None:
    page = await new_page(wiki.editor, wiki.space_id, "Dateien")
    data, mime = TEXTS[name]
    body = await uploaded(wiki.editor, page, name, data)
    assert body["mime"] == mime
    assert body["conversion"] == {
        "state": "queued",
        "error_code": None,
        "truncated": False,
        "converted_at": None,
        "switched_off": False,
        "version": 1,
    }
    row = await conversion_of(session, body["id"])
    assert row is not None
    assert row.state == ConversionState.QUEUED
    assert row.org_id == wiki.space.org_id
    assert row.attempts == 0 and row.leased_until is None


async def test_an_image_gets_no_row(wiki: Wiki, session: AsyncSession) -> None:
    page = await new_page(wiki.editor, wiki.space_id, "Bilder")
    body = await uploaded(wiki.editor, page, "logo.png", PNG)
    assert body["conversion"] is None
    assert await conversion_of(session, body["id"]) is None


async def test_an_imported_archives_text_files_are_queued(
    wiki: Wiki, session: AsyncSession
) -> None:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr("seite.md", "# Seite\n")
        archive.writestr("_attachments/seite/lies.txt", b"Hallo\n")
        archive.writestr("_attachments/seite/bild.png", PNG)
    r = await wiki.admin.post(
        f"/api/spaces/{wiki.space_id}/import",
        content=buffer.getvalue(),
        headers={"Content-Type": "application/zip"},
    )
    assert r.status_code == 200, r.text
    page = (
        await wiki.admin.get(f"/api/spaces/{wiki.space_id}/pages/by-path", params={"path": "seite"})
    ).json()
    items = (await wiki.admin.get(f"/api/pages/{page['id']}/attachments")).json()["items"]
    states = {i["filename"]: (i["conversion"] or {}).get("state") for i in items}
    assert states == {"lies.txt": "queued", "bild.png": None}


async def _list(wiki: Wiki, page: dict[str, Any]) -> list[dict[str, Any]]:
    r = await wiki.viewer.get(f"/api/pages/{page['id']}/attachments")
    assert r.status_code == 200, r.text
    items: list[dict[str, Any]] = r.json()["items"]
    return items


async def test_the_list_names_each_state_in_one_query(wiki: Wiki, session: AsyncSession) -> None:
    page = await new_page(wiki.editor, wiki.space_id, "Dateien")
    await publish_page(wiki, page)
    done = await uploaded(wiki.editor, page, "a.txt", b"eins\n")
    failed = await uploaded(wiki.editor, page, "b.md", b"zwei\n")
    queued = await uploaded(wiki.editor, page, "c.csv", b"x,y\n")
    image = await uploaded(wiki.editor, page, "d.png", PNG)
    for body, state in ((done, ConversionState.DONE), (failed, ConversionState.FAILED)):
        row = await conversion_of(session, body["id"])
        assert row is not None
        row.state = state
        if state == ConversionState.DONE:
            row.markdown, row.truncated, row.converted_at = "eins", True, utcnow()
        else:
            row.error_code = "conversion.empty"
        row.version = 2
    await session.flush()
    with sent(session) as statements:
        items = await _list(wiki, page)
    shown = {i["filename"]: i["conversion"] for i in items}
    assert shown["a.txt"]["state"] == "done" and shown["a.txt"]["truncated"] is True
    assert shown["a.txt"]["converted_at"] is not None and shown["a.txt"]["version"] == 2
    assert shown["b.md"] == {
        "state": "failed",
        "error_code": "conversion.empty",
        "truncated": False,
        "converted_at": None,
        "switched_off": False,
        "version": 2,
    }
    assert shown["c.csv"]["state"] == "queued"
    assert shown["d.png"] is None
    loading = [s for s in statements if "attachment_conversion" in s]
    assert len(loading) == 1, loading
    assert "markdown" not in loading[0].split("FROM")[0]  # the text is never listed
    assert {queued["id"], image["id"]} <= {i["id"] for i in items}


async def publish_page(wiki: Wiki, page: dict[str, Any]) -> None:
    r = await wiki.editor.post(
        f"/api/pages/{page['id']}/publish", json={"version": page["version"]}
    )
    assert r.status_code == 200, r.text


async def _actor(session: AsyncSession, wiki: Wiki, name: str) -> Any:
    return await actor_of(session, wiki.users[name])


async def _failed(session: AsyncSession, attachment_id: str) -> AttachmentConversion:
    row = await conversion_of(session, attachment_id)
    assert row is not None
    row.state, row.error_code, row.attempts = ConversionState.FAILED, "conversion.unavailable", 5
    row.version = 3
    await session.flush()
    return row


async def test_retry_queues_a_failed_conversion_at_its_version(
    wiki: Wiki, session: AsyncSession
) -> None:
    page = await new_page(wiki.editor, wiki.space_id, "Dateien")
    body = await uploaded(wiki.editor, page, "a.txt", b"eins\n")
    await _failed(session, body["id"])
    service = ConversionService(session)
    editor = await _actor(session, wiki, "editor")
    with pytest.raises(Conflict) as stale:
        await service.retry(editor, uuid.UUID(body["id"]), 2)
    assert stale.value.code == "attachment.conversion_version_conflict"
    attachment, row = await service.retry(editor, uuid.UUID(body["id"]), 3)
    assert str(attachment.id) == body["id"]  # the router answers both (review M5 RA4-6)
    assert (row.state, row.error_code, row.attempts, row.version) == (
        ConversionState.QUEUED,
        None,
        0,
        4,
    )
    assert row.leased_until is None and row.next_attempt_at <= utcnow()
    with pytest.raises(Conflict) as queued:
        await service.retry(editor, uuid.UUID(body["id"]), 4)
    assert queued.value.code == "attachment.conversion_state"
    assert queued.value.details == {"state": "queued"}


async def test_a_pdf_is_not_queued_again_while_nobody_converts_it(
    wiki: Wiki, session: AsyncSession, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Review M5 RA8-13: switched off since, it would wait for good."""
    monkeypatch.setattr(get_settings(), "convert_docling", True)
    page = await new_page(wiki.editor, wiki.space_id, "Dateien")
    body = await uploaded(wiki.editor, page, "a.pdf", b"%PDF-1.7\n")
    await _failed(session, body["id"])
    service = ConversionService(session)
    editor = await _actor(session, wiki, "editor")
    monkeypatch.setattr(get_settings(), "convert_docling", False)
    with pytest.raises(Conflict) as off:
        await service.retry(editor, uuid.UUID(body["id"]), 3)
    assert off.value.code == "attachment.conversion_off"
    monkeypatch.setattr(get_settings(), "convert_docling", True)
    _, row = await service.retry(editor, uuid.UUID(body["id"]), 3)
    assert row.state == ConversionState.QUEUED


async def test_retry_answers_like_an_unknown_attachment_where_she_may_not(
    wiki: Wiki, session: AsyncSession
) -> None:
    page = await new_page(wiki.editor, wiki.space_id, "Entwurf")  # a draft
    body = await uploaded(wiki.editor, page, "a.txt", b"eins\n")
    image = await uploaded(wiki.editor, page, "b.png", PNG)
    await _failed(session, body["id"])
    service = ConversionService(session)
    for name in ("outsider", "viewer"):
        actor = await _actor(session, wiki, name)
        for target in (body["id"], str(uuid.uuid4())):
            with pytest.raises(NotFound) as unseen:
                await service.retry(actor, uuid.UUID(target), 3)
            assert unseen.value.code == "attachment.not_found", (name, target)
    editor = await _actor(session, wiki, "editor")
    with pytest.raises(NotFound) as none:
        await service.retry(editor, uuid.UUID(image["id"]), 1)
    assert none.value.code == "attachment.not_convertible"
    rows = (await session.scalars(select(AttachmentConversion))).all()
    assert all(isinstance(r.attachment_id, uuid.UUID) for r in rows)
    assert isinstance(wiki.users["editor"], User)
