"""Knowledge kept from AI (Jan, 25 Dec 2026): a space is locked from its first moment, a
page's lock reaches the pages below it when asked to, and what is made or moved below a
locked page is locked with it."""

import io
import zipfile
from typing import Any

import pytest
from httpx import AsyncClient

from tests.factories_wiki import Wiki, new_page


async def _lock(client: AsyncClient, page: dict[str, Any], **body: Any) -> Any:
    if "version" not in body:
        body["version"] = (await client.get(f"/api/pages/{page['id']}")).json()["version"]
    data = {"no_ai": True} | body
    return await client.put(f"/api/pages/{page['id']}/ai-lock", json=data)


async def _locked(client: AsyncClient, *pages: dict[str, Any]) -> list[bool]:
    return [(await client.get(f"/api/pages/{p['id']}")).json()["no_ai"] for p in pages]


@pytest.fixture
async def branch(wiki: Wiki) -> list[dict[str, Any]]:
    """top > middle > leaf, and `beside` next to top (whose path begins like top's)."""
    top = await new_page(wiki.admin, wiki.space_id, "Personal")
    middle = await new_page(wiki.admin, wiki.space_id, "Verträge", parent_id=top["id"])
    leaf = await new_page(wiki.admin, wiki.space_id, "Muster", parent_id=middle["id"])
    beside = await new_page(wiki.admin, wiki.space_id, "Personal-Aushang")
    return [top, middle, leaf, beside]


async def test_a_space_is_closed_to_ai_from_its_first_moment(owner: AsyncClient) -> None:
    body = {"kind": "team", "name": "Personalakten", "ai_policy": "none"}
    r = await owner.post("/api/spaces", json=body)
    assert r.status_code == 201 and r.json()["ai_policy"] == "none", r.text
    body |= {"name": "Intern", "ai_policy": "restricted", "allowed_locations": ["local"]}
    r = await owner.post("/api/spaces", json=body)
    assert r.json()["allowed_locations"] == ["local"]
    for wrong in ({"ai_policy": "restricted"}, {"allowed_locations": ["local"]}):
        r = await owner.post("/api/spaces", json={"kind": "team", "name": "X"} | wrong)
        assert r.status_code == 422, r.text


async def test_the_lock_holds_for_one_page_unless_asked(
    wiki: Wiki, branch: list[dict[str, Any]]
) -> None:
    r = await _lock(wiki.admin, branch[0])
    assert r.status_code == 200, r.text
    assert await _locked(wiki.admin, *branch) == [True, False, False, False]


async def test_the_lock_with_everything_below(wiki: Wiki, branch: list[dict[str, Any]]) -> None:
    r = await _lock(wiki.admin, branch[0], with_children=True)
    assert r.status_code == 200 and r.json()["no_ai"] is True, r.text
    assert await _locked(wiki.admin, *branch) == [True, True, True, False]
    audit = (await wiki.admin.get("/api/admin/audit?action=page.ai_lock_set")).json()["items"]
    assert audit[0]["details"] == {"no_ai": True, "pages": 3}
    r = await _lock(wiki.admin, branch[0], no_ai=False, with_children=True)
    assert r.status_code == 200, r.text
    assert await _locked(wiki.admin, *branch) == [False] * 4


async def test_the_branch_lock_is_a_moderator_s_and_at_the_page_s_version(
    wiki: Wiki, branch: list[dict[str, Any]]
) -> None:
    r = await wiki.admin.post(f"/api/pages/{branch[0]['id']}/publish", json={"version": 1})
    assert r.status_code == 200, r.text
    r = await _lock(wiki.editor, branch[0], with_children=True)
    assert r.status_code == 403, r.text
    r = await _lock(wiki.moderator, branch[0], with_children=True, version=1)
    assert (r.status_code, r.json()["error"]["code"]) == (409, "page.version_conflict")
    r = await _lock(wiki.outsider, branch[0], with_children=True, version=1)
    assert r.status_code == 404
    assert await _locked(wiki.admin, *branch) == [False] * 4


async def test_a_page_made_below_a_locked_one_is_locked(
    wiki: Wiki, branch: list[dict[str, Any]]
) -> None:
    await _lock(wiki.admin, branch[0])
    made = await new_page(wiki.admin, wiki.space_id, "Neu", parent_id=branch[0]["id"])
    below_open = await new_page(wiki.admin, wiki.space_id, "Offen", parent_id=branch[1]["id"])
    assert made["no_ai"] is True and below_open["no_ai"] is False


async def test_a_page_moved_below_a_locked_one_is_locked_with_its_branch(
    wiki: Wiki, branch: list[dict[str, Any]]
) -> None:
    top, middle, leaf, beside = branch
    await _lock(wiki.admin, beside)
    body = {"parent_id": beside["id"], "position": None, "version": middle["version"]}
    r = await wiki.admin.post(f"/api/pages/{middle['id']}/move", json=body)
    assert r.status_code == 200 and r.json()["no_ai"] is True, r.text
    assert await _locked(wiki.admin, top, middle, leaf) == [False, True, True]
    # Moved out again it stays locked: lifting is somebody's own step.
    body = {"parent_id": None, "position": None, "version": r.json()["version"]}
    r = await wiki.admin.post(f"/api/pages/{middle['id']}/move", json=body)
    assert r.status_code == 200 and r.json()["no_ai"] is True, r.text


async def test_an_import_keeps_what_the_archive_says(
    wiki: Wiki, branch: list[dict[str, Any]], make_space: Any
) -> None:
    """Only the parent locked there: only the parent locked here."""
    await _lock(wiki.admin, branch[0])
    archive = await wiki.admin.get(f"/api/spaces/{wiki.space_id}/export")
    assert archive.status_code == 200
    target = await make_space(members=[(wiki.users["admin"], "admin")])
    r = await wiki.admin.post(
        f"/api/spaces/{target.id}/import",
        content=archive.content,
        headers={"content-type": "application/zip"},
    )
    assert r.status_code == 200, r.text
    assert r.json()["locked"] == 1, r.text


async def test_a_page_restored_below_a_page_locked_since_is_locked(
    wiki: Wiki, branch: list[dict[str, Any]]
) -> None:
    top, middle, leaf, _ = branch
    r = await wiki.admin.post(
        f"/api/pages/{middle['id']}/trash", json={"version": middle["version"]}
    )
    assert r.status_code < 300, r.text
    assert (await _lock(wiki.admin, top)).status_code == 200
    assert (await wiki.admin.post(f"/api/pages/{middle['id']}/restore")).status_code == 200
    assert await _locked(wiki.admin, middle, leaf) == [True, True]


@pytest.mark.parametrize(
    "files",
    [
        {"personal/neu.md": "# Neu\nx", "personal/neu/tief.md": "# Tief\ny"},
        {".obsidian/app.json": "{}", "Personal/Neu.md": "x", "Personal/Neu/Tief.md": "y"},
        {".obsidian/app.json": "{}", "Personal/Ordner/Tief.md": "y"},
    ],
    ids=["markdown", "vault", "vault-folder"],
)
async def test_what_is_imported_below_a_locked_page_is_locked_at_every_level(
    wiki: Wiki, files: dict[str, str]
) -> None:
    top = await new_page(wiki.admin, wiki.space_id, "Personal")
    assert (await _lock(wiki.admin, top)).status_code == 200
    packed = io.BytesIO()
    with zipfile.ZipFile(packed, "w") as archive:
        for name, text in files.items():
            archive.writestr(name, text)
    r = await wiki.admin.post(
        f"/api/spaces/{wiki.space_id}/import",
        content=packed.getvalue(),
        headers={"content-type": "application/zip"},
    )
    assert r.status_code == 200 and r.json()["locked"] == 2, r.text
    tree = (await wiki.admin.get(f"/api/spaces/{wiki.space_id}/pages/tree")).json()
    pages = tree if isinstance(tree, list) else tree["items"]
    assert len(pages) == 3 and all(await _locked(wiki.admin, *pages))


async def _trash(client: AsyncClient, page: dict[str, Any]) -> None:
    version = (await client.get(f"/api/pages/{page['id']}")).json()["version"]
    r = await client.post(f"/api/pages/{page['id']}/trash", json={"version": version})
    assert r.status_code < 300, r.text


async def test_a_page_restored_without_its_locked_parent_stays_locked(
    wiki: Wiki, branch: list[dict[str, Any]]
) -> None:
    top, middle, leaf, _ = branch
    await _trash(wiki.admin, leaf)
    assert (await _lock(wiki.admin, top, with_children=True)).status_code == 200
    await _trash(wiki.admin, middle)
    r = await wiki.admin.post(f"/api/pages/{leaf['id']}/restore")
    assert r.status_code == 200 and r.json()["no_ai"] is True, r.text


async def test_a_page_restored_alone_below_a_branch_locked_since_is_locked(wiki: Wiki) -> None:
    top = await new_page(wiki.admin, wiki.space_id, "Oben", content_md="x")
    mid = await new_page(wiki.admin, wiki.space_id, "Mitte", parent_id=top["id"], content_md="x")
    low = await new_page(wiki.admin, wiki.space_id, "Unten", parent_id=mid["id"], content_md="x")
    for page in (low, mid):
        r = await wiki.admin.post(
            f"/api/pages/{page['id']}/trash", json={"version": page["version"]}
        )
        assert r.status_code < 300, r.text
    r = await _lock(wiki.admin, top, with_children=True)
    assert r.status_code == 200, r.text
    r = await wiki.admin.post(f"/api/pages/{low['id']}/restore")
    assert r.status_code == 200, r.text
    assert r.json()["no_ai"], r.json()
