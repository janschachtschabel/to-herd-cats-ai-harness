"""Audit AU2: rights and privacy across the modules."""

import io
import zipfile

from tests.factories_wiki import Wiki, new_page, publish


async def _export(wiki: Wiki) -> bytes:
    r = await wiki.admin.get(f"/api/spaces/{wiki.space_id}/export")
    assert r.status_code == 200, r.text
    return r.content


async def test_a_page_locked_for_ai_stays_locked_through_export_and_import(wiki: Wiki) -> None:
    """AU2-1: the space's own export, imported again, brings the page and its file back
    open to AI (the search, agents, the semantic index), without a word in the result."""
    page = await publish(wiki.admin, await new_page(wiki.admin, wiki.space_id, "Gehaelter"))
    r = await wiki.admin.post(
        f"/api/pages/{page['id']}/attachments",
        params={"filename": "liste.txt"},
        content=b"geheim",
        headers={"Content-Type": "application/octet-stream"},
    )
    assert r.status_code == 201, r.text
    r = await wiki.admin.put(
        f"/api/attachments/{r.json()['id']}/ai-lock",
        json={"no_ai": True, "version": r.json()["version"]},
    )
    assert r.status_code == 200, r.text
    page = (await wiki.admin.get(f"/api/pages/{page['id']}")).json()
    r = await wiki.admin.put(
        f"/api/pages/{page['id']}/ai-lock", json={"no_ai": True, "version": page["version"]}
    )
    assert r.status_code == 200, r.text

    data = await _export(wiki)
    assert "gehaelter.md" in zipfile.ZipFile(io.BytesIO(data)).namelist()
    made = await wiki.admin.post("/api/spaces", json={"name": "Kopie", "kind": "team"})
    assert made.status_code == 201, made.text
    target = made.json()["id"]
    r = await wiki.admin.post(
        f"/api/spaces/{target}/import", content=data, headers={"Content-Type": "application/zip"}
    )
    assert r.status_code == 200, r.text
    assert (r.json()["created"], r.json()["attachments"]) == (1, 1)

    tree = (await wiki.admin.get(f"/api/spaces/{target}/pages/tree")).json()["items"]
    copy = (await wiki.admin.get(f"/api/pages/{tree[0]['id']}")).json()
    files = (await wiki.admin.get(f"/api/pages/{copy['id']}/attachments")).json()["items"]
    assert copy["no_ai"] is True
    assert files[0]["no_ai"] is True
