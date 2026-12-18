"""A page's search vector always fits (review M5 RA4-1): PostgreSQL refuses a full-text
vector over 1 MiB (SQLSTATE 54000), which a text within a page's 200,000 characters can
pass. The trigger `page_search_tsv` (migration `c4e6a8b0d2f5`) then covers as much of
the text as fits (the title always), so no page write answers 500 for its text's
density, whatever code writes: create, update, an attachment's or Drive file's
take-over, an import."""

import importlib.util
from pathlib import Path
from types import ModuleType
from typing import Any

from alembic.migration import MigrationContext
from alembic.operations import Operations
from httpx import AsyncClient
from sqlalchemy import text
from sqlalchemy.engine import Connection
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.wiki.models import MAX_CONTENT_CHARS
from tests.factories_wiki import Wiki, new_page, publish
from tests.test_conversion_search_fit import compounds


def _dense() -> str:
    return ("Zaunkönig Rotkehlchen " + compounds())[:MAX_CONTENT_CHARS]


async def _hits(client: AsyncClient, q: str) -> list[str]:
    r = await client.get("/api/search", params={"q": q})
    assert r.status_code == 200, r.text
    return [hit["id"] for hit in r.json()["items"]]


async def _lexemes(session: AsyncSession, page_id: str) -> int:
    found = await session.scalar(
        text("SELECT length(search_tsv) FROM page WHERE id = :id"), {"id": page_id}
    )
    return int(found or 0)


async def test_a_page_too_dense_for_one_vector_is_made_and_found_by_its_beginning(
    wiki: Wiki, session: AsyncSession
) -> None:
    made = await wiki.editor.post(
        f"/api/spaces/{wiki.space_id}/pages",
        json={"title": "Vogelliste", "content_md": _dense()},
    )
    assert made.status_code == 201, made.text
    page = await publish(wiki.editor, made.json())

    assert await _hits(wiki.viewer, "Zaunkönig") == [page["id"]]
    assert await _hits(wiki.viewer, "Vogelliste") == [page["id"]]
    assert await _lexemes(session, page["id"]) > 2


async def test_saving_a_text_too_dense_for_one_vector_is_no_500(wiki: Wiki) -> None:
    page: dict[str, Any] = await new_page(wiki.editor, wiki.space_id, "Liste")
    saved = await wiki.editor.patch(
        f"/api/pages/{page['id']}",
        json={"content_md": _dense(), "version": page["version"]},
    )
    assert saved.status_code == 200, saved.text
    published = await publish(wiki.editor, saved.json())
    assert await _hits(wiki.viewer, "Rotkehlchen") == [published["id"]]


async def test_an_ordinary_page_is_indexed_whole(wiki: Wiki) -> None:
    words = " ".join(f"wort{n}" for n in range(2000)) + " Schlusswort"
    page = await publish(
        wiki.editor, await new_page(wiki.editor, wiki.space_id, "Ganz", content_md=words)
    )
    assert await _hits(wiki.viewer, "Schlusswort") == [page["id"]]


async def test_a_new_title_is_indexed_again(wiki: Wiki) -> None:
    page = await new_page(wiki.editor, wiki.space_id, "Altname")
    renamed = await wiki.editor.patch(
        f"/api/pages/{page['id']}", json={"title": "Neuname", "version": page["version"]}
    )
    assert renamed.status_code == 200, renamed.text
    published = await publish(wiki.editor, renamed.json())
    assert await _hits(wiki.viewer, "Neuname") == [published["id"]]
    assert await _hits(wiki.viewer, "Altname") == []


def _migration() -> ModuleType:
    path = next(Path(__file__).resolve().parents[1].glob("alembic/versions/*c4e6a8b0d2f5*.py"))
    spec = importlib.util.spec_from_file_location("page_search_bound", path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


async def test_going_below_the_migration_keeps_a_page_too_dense_for_one_vector(
    wiki: Wiki, session: AsyncSession
) -> None:
    """Module review M5 MA5-4: the downgrade re-creates the generated column over at
    most `DOWN_CHARS` of the text, so the page the migration was written for does not
    stop it (rolled back with the test)."""
    made = await wiki.editor.post(
        f"/api/spaces/{wiki.space_id}/pages",
        json={"title": "Vogelliste", "content_md": _dense()},
    )
    assert made.status_code == 201, made.text
    migration = _migration()

    def below(connection: Connection) -> None:
        with Operations.context(MigrationContext.configure(connection)):
            migration.downgrade()

    connection = await session.connection()
    await connection.run_sync(below)
    assert await _lexemes(session, made.json()["id"]) > 2
