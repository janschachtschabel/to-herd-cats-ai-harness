"""Review of people's profiles and a space's files (24 Dec 2026)."""

import asyncio
import uuid
from pathlib import Path

import pytest
from httpx import AsyncClient
from sqlalchemy import func, select

from app.core.errors import AppError
from app.modules.users.photo import clean
from app.modules.wiki.models import Page
from tests.factories import PASSWORD
from tests.real_db import MakeRealClient, RealDb
from tests.test_profile_presentation import _me, change

PROGRESSIVE = (Path(__file__).parent / "data" / "people" / "progressive.jpg").read_bytes()


@pytest.mark.parametrize("name", ["\u200b", "\u2060\ufeff", "\u00ad", "\u3164", "\u2800"])
async def test_a_name_nobody_can_see_is_refused(member_client: AsyncClient, name: str) -> None:
    """The name is the link at messages and the card in the team: it must show."""
    r = await change(member_client, name=name)
    assert r.status_code == 422, (await _me(member_client))["name"].encode("unicode_escape")


def test_a_picture_with_thousands_of_scans_is_refused() -> None:
    """Each scan of a progressive picture costs every viewer's browser a whole pass."""
    start = PROGRESSIVE.rindex(b"\xff\xda")
    scan = PROGRESSIVE[start:-2]
    short = scan[: 2 + int.from_bytes(scan[2:4])] + b"\x00"
    bomb = PROGRESSIVE[:start] + short * 15_000 + b"\xff\xd9"
    assert len(bomb) <= 256 * 1024
    with pytest.raises(AppError):
        clean(bomb)


async def test_two_at_once_make_one_page_for_files(
    real_db: RealDb, make_real_client: MakeRealClient
) -> None:
    """Sound: the tree's lock lets one of several requests make the page."""
    client = await make_real_client()
    body = {"email": real_db.member_email, "password": PASSWORD}
    assert (await client.post("/api/auth/login", json=body)).is_success
    spaces = (await client.get("/api/spaces")).json()["items"]
    space_id = next(s["id"] for s in spaces if s["kind"] == "personal")
    url = f"/api/spaces/{space_id}/files/page"
    made = await asyncio.gather(*[client.post(url) for _ in range(4)])
    assert {r.status_code for r in made} == {200}, [r.text for r in made]
    assert len({r.json()["page_id"] for r in made}) == 1
    async with real_db.database.session_factory() as session:
        count = select(func.count()).where(Page.space_id == uuid.UUID(space_id))
        assert await session.scalar(count) == 1


async def test_a_new_name_reaches_the_persons_own_space(member_client: AsyncClient) -> None:
    """The space was named after her when she was made; others (admins) read that name."""
    await change(member_client, name="Neuer Name")
    spaces = (await member_client.get("/api/spaces")).json()["items"]
    assert [s["name"] for s in spaces if s["kind"] == "personal"] == ["Neuer Name"]


async def test_ones_own_space_comes_first_however_young(
    member_client: AsyncClient, owner: AsyncClient
) -> None:
    """The sidebar loads a page; the own space must not hide behind older ones."""
    me = await _me(owner)
    listed = (await owner.get("/api/spaces")).json()["items"]
    [mine] = [s["id"] for s in listed if s["owner_user_id"] == me["id"]]
    assert mine != min(s["id"] for s in listed)  # others are older
    for params in ({"include_others_personal": False}, {}):
        seen, cursor = [], None
        while True:
            query = {**params, "limit": 1} | ({"cursor": cursor} if cursor else {})
            page = (await owner.get("/api/spaces", params=query)).json()
            seen += [s["id"] for s in page["items"]]
            if (cursor := page["next_cursor"]) is None:
                break
        whole = (await owner.get("/api/spaces", params=params)).json()["items"]
        assert seen == [s["id"] for s in whole]
        assert seen[0] == mine
        assert len(set(seen)) == len(seen)


async def test_a_space_named_otherwise_keeps_its_name(member_client: AsyncClient) -> None:
    space = next(
        s
        for s in (await member_client.get("/api/spaces")).json()["items"]
        if s["kind"] == "personal"
    )
    url = f"/api/spaces/{space['id']}"
    body = {"name": "Werkstatt", "version": space["version"]}
    assert (await member_client.patch(url, json=body)).status_code == 200
    await change(member_client, name="Neuer Name")
    assert (await member_client.get(url)).json()["name"] == "Werkstatt"
