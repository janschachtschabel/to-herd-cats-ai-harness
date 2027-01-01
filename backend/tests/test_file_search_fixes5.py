"""Fixes of review M5 task 5 in the file search (RA5-2): files are ranked only once
the reader's sight passed them, and a query without a positive term finds no file and
reads no conversion (the GIN index could not serve it)."""

import json
from typing import Any

from httpx import AsyncClient
from sqlalchemy import text
from sqlalchemy.dialects import postgresql
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.access import Actor, draft_space_ids, visible_space_ids
from app.core.principal import Principal, SystemRole
from app.modules.wiki.file_search_repository import FileScope, FileSearchRepository
from tests.factories_conversion import converted, uploaded
from tests.factories_wiki import Wiki, new_page, publish


async def _files(client: AsyncClient, q: str) -> list[str]:
    r = await client.get("/api/search", params={"q": q, "types": "file"})
    assert r.status_code == 200, r.text
    return [hit["id"] for hit in r.json()["items"]]


async def _file(wiki: Wiki, session: AsyncSession, content: str) -> dict[str, Any]:
    page = await publish(wiki.editor, await new_page(wiki.editor, wiki.space_id, "Küche"))
    body = await uploaded(wiki.editor, page, "notiz.txt", content.encode())
    await converted(session, body["id"], content)
    return body


def _scanned(node: dict[str, Any]) -> float:
    """Rows a plan read from `attachment_conversion`, summed over the plan."""
    rows = 0.0
    if node.get("Relation Name") == "attachment_conversion":
        rows += node.get("Actual Rows", 0) * node.get("Actual Loops", 0)
    return rows + sum(_scanned(child) for child in node.get("Plans", []))


async def test_a_query_with_only_negated_terms_finds_no_file_and_reads_none(
    wiki: Wiki, session: AsyncSession
) -> None:
    body = await _file(wiki, session, "Im Schrank steht Kaffee für alle.")
    assert await _files(wiki.viewer, "-Tee") == []
    assert await _files(wiki.viewer, "-Tee -Milch") == []
    assert await _files(wiki.viewer, "Kaffee -Tee") == [body["id"]]  # a positive term
    user = wiki.users["viewer"]
    viewer = Actor(user.org_id, Principal.user(user.id), SystemRole(user.system_role), frozenset())
    scope = FileScope(viewer.org_id, visible_space_ids(viewer), draft_space_ids(viewer))
    stmt = FileSearchRepository(session, scope).ranked("-Tee", space_id=None, ai=None)
    sql = stmt.compile(dialect=postgresql.dialect(), compile_kwargs={"literal_binds": True})
    # whatever joins the planner picks from the tables' statistics, which autovacuum may
    # renew at any time: a plan that hashes the conversions reads them before it finds
    # the first step empty
    await session.execute(text("ANALYZE"))
    for nestloop in ("on", "off"):
        await session.execute(text(f"SET LOCAL enable_nestloop = {nestloop}"))
        explained = await session.execute(text(f"EXPLAIN (ANALYZE, FORMAT JSON) {sql}"))
        plan = explained.scalar_one()
        plan = json.loads(plan) if isinstance(plan, str) else plan
        assert _scanned(plan[0]["Plan"]) == 0, nestloop
