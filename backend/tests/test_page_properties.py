"""A page's properties (spec 2026-12-25-obsidian): the YAML of a note the app does not lead
itself, kept as written, shown as names and values."""

import io
import zipfile

import pytest

from tests.factories_wiki import Wiki, new_page

YAML = 'autor: "Ada"\nthemen:\n  - eins\n  - zwei\n# ein Kommentar'


async def test_properties_are_kept_and_listed(wiki: Wiki) -> None:
    page = await new_page(wiki.editor, wiki.space_id, "Buch")
    assert (page["properties"], page["property_list"]) == ("", [])
    url = f"/api/pages/{page['id']}/properties"
    r = await wiki.editor.put(url, json={"properties": YAML + "\r\n", "version": 1})
    assert r.status_code == 200, r.text
    assert (r.json()["properties"], r.json()["version"]) == (YAML, 2)
    assert r.json()["property_list"] == [
        {"name": "autor", "values": ["Ada"]},
        {"name": "themen", "values": ["eins", "zwei"]},
    ]
    r = await wiki.editor.put(url, json={"properties": "kaputt: [", "version": 2})
    assert (r.json()["properties"], r.json()["property_list"]) == ("kaputt: [", None)
    r = await wiki.editor.put(url, json={"properties": "", "version": 2})
    assert (r.status_code, r.json()["error"]["code"]) == (409, "page.version_conflict")
    r = await wiki.editor.put(url, json={"properties": "kaputt: [", "version": 3})
    assert r.json()["version"] == 3  # nothing changed


@pytest.mark.parametrize("text", ["a: 1\n---\nb: 2", "a: \u0000", "a: " + "x" * 20_000])
async def test_what_a_note_could_not_hold_is_refused(wiki: Wiki, text: str) -> None:
    page = await new_page(wiki.editor, wiki.space_id, "Buch")
    r = await wiki.editor.put(
        f"/api/pages/{page['id']}/properties", json={"properties": text, "version": 1}
    )
    assert r.status_code == 422


async def test_only_who_edits_the_page_sets_them(wiki: Wiki) -> None:
    page = await new_page(wiki.editor, wiki.space_id, "Buch")
    body = {"properties": YAML, "version": 1}
    url = f"/api/pages/{page['id']}"
    assert (await wiki.viewer.put(f"{url}/properties", json=body)).status_code == 404  # a draft
    await wiki.editor.post(f"{url}/publish", json={"version": 1})
    assert (await wiki.viewer.put(f"{url}/properties", json=body)).status_code == 403
    assert (await wiki.outsider.put(f"{url}/properties", json=body)).status_code == 404


async def test_the_markdown_archive_carries_them(wiki: Wiki) -> None:
    page = await new_page(wiki.moderator, wiki.space_id, "Buch", content_md="Text.\n")
    await wiki.moderator.put(
        f"/api/pages/{page['id']}/properties", json={"properties": YAML, "version": 1}
    )
    data = (await wiki.moderator.get(f"/api/spaces/{wiki.space_id}/export")).content
    text = zipfile.ZipFile(io.BytesIO(data)).read("buch.md").decode()
    assert text.endswith(f"tags: []\n{YAML}\n---\nText.\n")
    r = await wiki.admin.post("/api/spaces", json={"name": "Neu", "kind": "team"})
    space = r.json()["id"]
    r = await wiki.admin.post(
        f"/api/spaces/{space}/import", content=data, headers={"Content-Type": "application/zip"}
    )
    assert r.json()["created"] == 1, r.text
    r = await wiki.admin.get(f"/api/spaces/{space}/pages/by-path", params={"path": "buch"})
    assert (r.json()["properties"], r.json()["content_md"]) == (YAML, "Text.\n")
