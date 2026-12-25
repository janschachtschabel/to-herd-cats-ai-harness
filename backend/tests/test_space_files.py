"""A space's files in one list and its page for loose files (`wiki/space_files.py`)."""

import uuid
from typing import Any

from httpx import AsyncClient, Response
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.users.models import User
from app.modules.wiki.models import Page

TEXT = b"some words"


async def _space(client: AsyncClient, kind: str) -> str:
    spaces = (await client.get("/api/spaces")).json()["items"]
    return next(s["id"] for s in spaces if s["kind"] == kind)


async def _team(owner: AsyncClient, member: User, role: str) -> str:
    r = await owner.post("/api/spaces", json={"name": "Nord", "kind": "team"})
    assert r.status_code == 201, r.text
    space_id: str = r.json()["id"]
    r = await owner.put(
        f"/api/spaces/{space_id}/members",
        json={"member_type": "user", "member_id": str(member.id), "role": role},
    )
    assert r.is_success, r.text
    return space_id


async def _page(client: AsyncClient, space_id: str, title: str, *, publish: bool = True) -> str:
    page = (await client.post(f"/api/spaces/{space_id}/pages", json={"title": title})).json()
    if publish:
        r = await client.post(f"/api/pages/{page['id']}/publish", json={"version": page["version"]})
        assert r.is_success, r.text
    return str(page["id"])


async def _upload(client: AsyncClient, page_id: str, name: str) -> dict[str, Any]:
    r = await client.post(
        f"/api/pages/{page_id}/attachments", params={"filename": name}, content=TEXT
    )
    assert r.status_code == 201, r.text
    return dict(r.json())


async def _files(client: AsyncClient, space_id: str, **params: Any) -> Response:
    return await client.get(f"/api/spaces/{space_id}/files", params=params)


async def _names(client: AsyncClient, space_id: str, **params: Any) -> list[str]:
    r = await _files(client, space_id, **params)
    assert r.status_code == 200, r.text
    return [f["filename"] for f in r.json()["items"]]


async def test_the_files_of_all_pages_newest_first(member_client: AsyncClient) -> None:
    space_id = await _space(member_client, "personal")
    one, two = [await _page(member_client, space_id, t) for t in ("Eins", "Zwei")]
    for page_id, name in ((one, "a.txt"), (two, "b_1.txt"), (one, "c.txt")):
        await _upload(member_client, page_id, name)
    first = (await _files(member_client, space_id, limit=2)).json()
    assert [(f["filename"], f["page_title"]) for f in first["items"]] == [
        ("c.txt", "Eins"),
        ("b_1.txt", "Zwei"),
    ]
    assert await _names(member_client, space_id, cursor=first["next_cursor"]) == ["a.txt"]
    assert await _names(member_client, space_id, q="B_") == ["b_1.txt"]


def _page_out(page_id: str, title: str, no_ai: bool = False) -> dict[str, object]:
    return {"page_id": page_id, "title": title, "no_ai": no_ai}


async def test_the_page_says_when_no_ai_reads_what_is_put_there(owner: AsyncClient) -> None:
    body = {"kind": "team", "name": "Akten", "ai_policy": "none"}
    space = (await owner.post("/api/spaces", json=body)).json()
    url = f"/api/spaces/{space['id']}/files/page"
    made = (await owner.post(url)).json()
    assert made["no_ai"] is True  # the whole space is locked
    body = {"version": space["version"], "ai_policy": "open"}
    r = await owner.patch(f"/api/spaces/{space['id']}", json=body)
    assert r.status_code == 200, r.text
    assert (await owner.post(url)).json()["no_ai"] is False
    page = (await owner.get(f"/api/pages/{made['page_id']}")).json()
    lock = {"version": page["version"], "no_ai": True}
    assert (await owner.put(f"/api/pages/{page['id']}/ai-lock", json=lock)).status_code == 200
    assert (await owner.post(url)).json()["no_ai"] is True


async def test_files_are_seen_as_their_pages_are(
    owner: AsyncClient, member_client: AsyncClient, member: User
) -> None:
    space_id = await _team(owner, member, "viewer")
    shown, trashed = [await _page(owner, space_id, t) for t in ("Offen", "Weg")]
    draft = await _page(owner, space_id, "Entwurf", publish=False)
    for page_id, name in ((shown, "offen.txt"), (draft, "entwurf.txt"), (trashed, "weg.txt")):
        await _upload(owner, page_id, name)
    page = (await owner.get(f"/api/pages/{trashed}")).json()
    r = await owner.post(f"/api/pages/{trashed}/trash", json={"version": page["version"]})
    assert r.is_success, r.text
    assert await _names(owner, space_id) == ["entwurf.txt", "offen.txt"]
    assert await _names(member_client, space_id) == ["offen.txt"]


async def test_another_persons_space_does_not_exist(
    owner: AsyncClient, member_client: AsyncClient
) -> None:
    theirs = await _space(owner, "personal")
    page_id = (await owner.post(f"/api/spaces/{theirs}/files/page")).json()["page_id"]
    await _upload(owner, page_id, "privat.txt")
    for space_id in (theirs, str(uuid.uuid4())):
        for r in (
            await _files(member_client, space_id),
            await member_client.post(f"/api/spaces/{space_id}/files/page"),
        ):
            assert (r.status_code, r.json()["error"]["code"]) == (404, "space.not_found")
    mine = await _space(member_client, "personal")
    assert await _names(member_client, mine, q="privat") == []


async def test_loose_files_go_to_one_page_all_readers_see(
    owner: AsyncClient, member_client: AsyncClient, member: User
) -> None:
    space_id = await _team(owner, member, "viewer")
    url = f"/api/spaces/{space_id}/files/page"
    assert (await member_client.post(url)).status_code == 403
    first = (await owner.post(url)).json()
    assert first["title"] == "Ablage"
    assert (await owner.post(url)).json() == first
    await _upload(owner, first["page_id"], "plan.txt")
    assert await _names(member_client, space_id) == ["plan.txt"]


async def test_a_trashed_page_for_files_is_replaced_a_renamed_one_kept(
    member_client: AsyncClient,
) -> None:
    space_id = await _space(member_client, "personal")
    url = f"/api/spaces/{space_id}/files/page"
    page_id = (await member_client.post(url)).json()["page_id"]
    page = (await member_client.get(f"/api/pages/{page_id}")).json()
    body = {"title": "Kram", "version": page["version"]}
    page = (await member_client.patch(f"/api/pages/{page_id}", json=body)).json()
    assert (await member_client.post(url)).json() == _page_out(page_id, "Kram")
    await member_client.post(f"/api/pages/{page_id}/trash", json={"version": page["version"]})
    assert (await member_client.post(url)).json()["page_id"] != page_id


async def test_the_page_is_named_in_the_persons_language(
    member_client: AsyncClient, member: User, session: AsyncSession
) -> None:
    member.locale = "en"
    await session.flush()
    space_id = await _space(member_client, "personal")
    made = await member_client.post(f"/api/spaces/{space_id}/files/page")
    assert made.json()["title"] == "Files"
    pages = select(func.count()).where(Page.space_id == uuid.UUID(space_id))
    assert await session.scalar(pages) == 1


async def test_a_page_titled_so_already_takes_the_files(member_client: AsyncClient) -> None:
    space_id = await _space(member_client, "personal")
    url = f"/api/spaces/{space_id}/files/page"
    files = await _page(member_client, space_id, "Files")
    page_id = await _page(member_client, space_id, "Ablage")
    assert (await member_client.post(url)).json() == _page_out(page_id, "Ablage")
    assert files != page_id
    # It is the one from now on, whatever it is called later.
    page = (await member_client.get(f"/api/pages/{page_id}")).json()
    body = {"title": "Kram", "version": page["version"]}
    assert (await member_client.patch(f"/api/pages/{page_id}", json=body)).is_success
    assert (await member_client.post(url)).json() == _page_out(page_id, "Kram")


async def test_only_a_live_published_page_at_the_top_is_taken(member_client: AsyncClient) -> None:
    space_id = await _space(member_client, "personal")
    draft = await _page(member_client, space_id, "Ablage", publish=False)
    trashed = await _page(member_client, space_id, "Files")
    page = (await member_client.get(f"/api/pages/{trashed}")).json()
    body = {"version": page["version"]}
    assert (await member_client.post(f"/api/pages/{trashed}/trash", json=body)).is_success
    parent = await _page(member_client, space_id, "Projekt")
    r = await member_client.post(
        f"/api/spaces/{space_id}/pages", json={"title": "Ablage", "parent_id": parent}
    )
    below = r.json()
    body = {"version": below["version"]}
    assert (await member_client.post(f"/api/pages/{below['id']}/publish", json=body)).is_success
    made = (await member_client.post(f"/api/spaces/{space_id}/files/page")).json()["page_id"]
    assert made not in (draft, trashed, below["id"])
