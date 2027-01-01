"""Pages marked as templates, and new pages made from them (spec 2027-01-01-seitenbaum)."""

from typing import Any

from httpx import AsyncClient

from tests.factories_wiki import Wiki, new_page, publish, wiki

__all__ = ["wiki"]


async def _mark(client: AsyncClient, page: dict[str, Any], is_template: bool = True) -> Any:
    body = {"is_template": is_template, "version": page["version"]}
    return await client.put(f"/api/pages/{page['id']}/template", json=body)


async def _from(client: AsyncClient, space: str, template: object, **more: object) -> Any:
    body = {"title": "Runde im Mai", "template_id": str(template), **more}
    return await client.post(f"/api/spaces/{space}/pages", json=body)


async def test_an_editor_marks_a_page_and_takes_the_mark_away(wiki: Wiki) -> None:
    page = await new_page(wiki.editor, wiki.space_id, "Besprechung", content_md="## Themen")
    assert page["is_template"] is False

    marked = (await _mark(wiki.editor, page)).json()
    assert marked["is_template"] is True
    assert marked["version"] == page["version"] + 1
    assert marked["collab_generation"] == page["collab_generation"]  # live editing goes on
    tree = (await wiki.editor.get(f"/api/spaces/{wiki.space_id}/pages/tree")).json()["items"]
    assert [node["is_template"] for node in tree if node["id"] == page["id"]] == [True]

    stale = await _mark(wiki.editor, page, False)
    assert (stale.status_code, stale.json()["error"]["code"]) == (409, "page.version_conflict")
    assert (await _mark(wiki.editor, marked, False)).json()["is_template"] is False


async def test_a_reader_marks_nothing(wiki: Wiki) -> None:
    page = await publish(wiki.moderator, await new_page(wiki.editor, wiki.space_id, "Vorlage"))
    assert (await _mark(wiki.viewer, page)).status_code == 403
    assert (await _mark(wiki.outsider, page)).status_code == 404


async def test_a_page_made_from_a_template_has_its_text_and_properties(wiki: Wiki) -> None:
    page = await new_page(wiki.editor, wiki.space_id, "Besprechung", content_md="## Themen")
    url = f"/api/pages/{page['id']}/properties"
    with_properties = await wiki.editor.put(
        url, json={"properties": "art: runde", "version": page["version"]}
    )
    marked = (await _mark(wiki.editor, with_properties.json())).json()

    made = (await _from(wiki.editor2, wiki.space_id, page["id"])).json()
    assert (made["title"], made["content_md"]) == ("Runde im Mai", "## Themen")
    assert made["properties"] == "art: runde"
    assert made["is_template"] is False
    assert made["status"] == "draft"
    assert made["no_ai"] is False
    assert marked["content_md"] == "## Themen"


async def test_a_page_from_a_template_locked_for_ai_is_locked(wiki: Wiki) -> None:
    page = await new_page(wiki.editor, wiki.space_id, "Gespräch", content_md="vertraulich")
    marked = (await _mark(wiki.editor, page)).json()
    lock = {"no_ai": True, "version": marked["version"]}
    locked = await wiki.moderator.put(f"/api/pages/{page['id']}/ai-lock", json=lock)
    assert locked.status_code == 200, locked.text
    assert (await _from(wiki.editor, wiki.space_id, page["id"])).json()["no_ai"] is True


async def test_only_a_template_of_the_space_that_one_sees_serves(wiki: Wiki) -> None:
    plain = await new_page(wiki.editor, wiki.space_id, "Keine Vorlage")
    mine = (await wiki.editor.get("/api/spaces")).json()["items"]
    own = next(s["id"] for s in mine if s["kind"] == "personal")
    elsewhere = await new_page(wiki.editor, own, "Meine Vorlage")
    marked = (await _mark(wiki.editor, elsewhere)).json()
    for template in (plain["id"], marked["id"], "00000000-0000-7000-8000-000000000000"):
        r = await _from(wiki.editor, wiki.space_id, template)
        assert (r.status_code, r.json()["error"]["code"]) == (422, "page.template_not_found")

    trashed = (await _mark(wiki.editor, plain)).json()
    gone = await wiki.moderator.post(
        f"/api/pages/{plain['id']}/trash", json={"version": trashed["version"]}
    )
    assert gone.status_code == 204, gone.text
    assert (await _from(wiki.editor, wiki.space_id, plain["id"])).status_code == 422


async def test_a_template_and_a_text_of_ones_own_exclude_each_other(wiki: Wiki) -> None:
    page = await new_page(wiki.editor, wiki.space_id, "Besprechung")
    await _mark(wiki.editor, page)
    r = await _from(wiki.editor, wiki.space_id, page["id"], content_md="eigener Text")
    assert r.status_code == 422
