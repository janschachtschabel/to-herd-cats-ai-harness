"""The preview of a converted file and "Neu umwandeln" (plan M5 rest, decision 8, task
4): `GET /api/attachments/{id}/markdown` names the state and, only when done, the
text; `POST /api/attachments/{id}/conversion` queues a failed one again at its
version, `page.edit` on its page, audited without the file's name or text."""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.audit.models import AuditLog
from app.modules.wiki.conversion_models import ConversionState
from tests.factories_conversion import conversion_of, converted, failed, uploaded
from tests.factories_wiki import Wiki, new_page, publish

PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 64


async def test_a_queued_file_names_its_state_and_no_text(wiki: Wiki) -> None:
    page = await new_page(wiki.editor, wiki.space_id, "Dateien")
    body = await uploaded(wiki.editor, page, "a.txt", b"eins\n")
    r = await wiki.editor.get(f"/api/attachments/{body['id']}/markdown")
    assert r.status_code == 200, r.text
    assert r.json() == {
        "state": "queued",
        "error_code": None,
        "truncated": False,
        "markdown": None,
        "converted_at": None,
        "version": 1,
    }
    assert r.headers["cache-control"] == "private, no-cache"


async def test_a_done_file_gives_its_text(wiki: Wiki, session: AsyncSession) -> None:
    page = await publish(wiki.editor, await new_page(wiki.editor, wiki.space_id, "Dateien"))
    body = await uploaded(wiki.editor, page, "a.md", b"# Eins\n")
    row = await converted(session, body["id"], "# Eins\n", truncated=True)
    r = await wiki.viewer.get(f"/api/attachments/{body['id']}/markdown")
    assert r.status_code == 200, r.text
    got = r.json()
    assert (got["state"], got["markdown"], got["truncated"], got["version"]) == (
        "done",
        "# Eins\n",
        True,
        row.version,
    )
    assert got["converted_at"] is not None


async def test_a_failed_file_names_its_code(wiki: Wiki, session: AsyncSession) -> None:
    page = await new_page(wiki.editor, wiki.space_id, "Dateien")
    body = await uploaded(wiki.editor, page, "a.txt", b"eins\n")
    await failed(session, body["id"], "conversion.too_costly")
    got = (await wiki.editor.get(f"/api/attachments/{body['id']}/markdown")).json()
    assert (got["state"], got["error_code"], got["markdown"]) == (
        "failed",
        "conversion.too_costly",
        None,
    )


async def test_a_file_without_conversion_is_not_convertible(wiki: Wiki) -> None:
    page = await new_page(wiki.editor, wiki.space_id, "Bilder")
    body = await uploaded(wiki.editor, page, "a.png", PNG)
    r = await wiki.editor.get(f"/api/attachments/{body['id']}/markdown")
    assert r.status_code == 404 and r.json()["error"]["code"] == "attachment.not_convertible"


async def test_retry_queues_a_failed_file_again(wiki: Wiki, session: AsyncSession) -> None:
    page = await new_page(wiki.editor, wiki.space_id, "Dateien")
    body = await uploaded(wiki.editor, page, "geheim.txt", b"eins\n")
    row = await failed(session, body["id"])
    url = f"/api/attachments/{body['id']}/conversion"
    stale = await wiki.editor.post(url, json={"version": row.version - 1})
    assert stale.status_code == 409
    assert stale.json()["error"]["code"] == "attachment.conversion_version_conflict"
    r = await wiki.editor.post(url, json={"version": row.version})
    assert r.status_code == 200, r.text
    assert r.json()["id"] == body["id"]
    conversion = r.json()["conversion"]
    assert (conversion["state"], conversion["error_code"], conversion["converted_at"]) == (
        "queued",
        None,
        None,
    )
    again = await wiki.editor.post(url, json={"version": conversion["version"]})
    assert again.status_code == 409
    assert again.json()["error"] | {"trace_id": None} == {
        "code": "attachment.conversion_state",
        "message": again.json()["error"]["message"],
        "details": {"state": "queued"},
        "trace_id": None,
    }
    fresh = await conversion_of(session, body["id"])
    assert fresh is not None and fresh.state == ConversionState.QUEUED
    audits = list(
        await session.scalars(
            select(AuditLog).where(AuditLog.action == "attachment.conversion_retried")
        )
    )
    assert [(a.target_type, str(a.target_id)) for a in audits] == [("attachment", body["id"])]
    assert audits[0].details == {"page_id": page["id"]}


async def test_retry_needs_the_pages_edit_right(wiki: Wiki, session: AsyncSession) -> None:
    page = await publish(wiki.editor, await new_page(wiki.editor, wiki.space_id, "Dateien"))
    body = await uploaded(wiki.editor, page, "a.txt", b"eins\n")
    row = await failed(session, body["id"])
    r = await wiki.viewer.post(
        f"/api/attachments/{body['id']}/conversion", json={"version": row.version}
    )
    assert r.status_code == 403 and r.json()["error"]["code"] == "auth.permission_denied"


async def test_retry_of_a_file_without_conversion(wiki: Wiki) -> None:
    page = await new_page(wiki.editor, wiki.space_id, "Bilder")
    body = await uploaded(wiki.editor, page, "a.png", PNG)
    r = await wiki.editor.post(f"/api/attachments/{body['id']}/conversion", json={"version": 1})
    assert r.status_code == 404 and r.json()["error"]["code"] == "attachment.not_convertible"
