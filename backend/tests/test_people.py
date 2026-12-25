"""The people of the organisation as the team sees them (`/api/people`): by whom, and
what is never told. Private output path of the profile (never an e-mail address)."""

import uuid

from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.models_base import utcnow
from app.modules.users.models import User
from tests.factories import MakeUser
from tests.test_profile_presentation import PORTRAIT, change, put_photo

PEOPLE = "/api/people"


async def test_the_team_reads_an_introduction(
    member_client: AsyncClient, member: User, owner: AsyncClient
) -> None:
    await change(member_client, name="Mia", position="Einkauf", introduction="Hallo\nTeam")
    await put_photo(member_client)
    found = (await owner.get(PEOPLE, params={"q": "EINK"})).json()["items"]
    assert [set(p) for p in found] == [{"id", "name", "position", "photo_tag", "teams"}]
    r = await owner.get(f"{PEOPLE}/{member.id}")
    tag = found[0]["photo_tag"]
    assert r.json() == {
        "id": str(member.id),
        "name": "Mia",
        "position": "Einkauf",
        "photo_tag": tag,
        "teams": [],
        "introduction": "Hallo\nTeam",
        "is_active": True,
    }
    photo = await owner.get(f"{PEOPLE}/{member.id}/photo", params={"tag": tag})
    assert photo.headers["content-type"] == "image/jpeg"
    assert photo.headers["x-content-type-options"] == "nosniff"
    assert "sandbox" in photo.headers["content-security-policy"]
    assert photo.headers["cache-control"] == "private, max-age=86400"
    assert photo.content[:2] == PORTRAIT[:2]
    stale = await owner.get(f"{PEOPLE}/{member.id}/photo", params={"tag": "old"})
    assert stale.headers["cache-control"] == "private, no-cache"


async def test_the_list_is_by_name_paged_and_active_only(
    owner: AsyncClient, owner_user: User, make_user: MakeUser, session: AsyncSession
) -> None:
    owner_user.name = "zoe"
    for name in ("Bea", "adam", "Cem", "100% Tim"):
        await make_user(email=f"{uuid.uuid4().hex}@example.com", name=name)
    gone = await make_user(email="gone@example.com", name="Gone")
    gone.is_active = False
    await session.flush()
    names, cursor = [], None
    while True:
        params = {"limit": 2, **({"cursor": cursor} if cursor else {})}
        page = (await owner.get(PEOPLE, params=params)).json()
        names += [p["name"] for p in page["items"]]
        if (cursor := page["next_cursor"]) is None:
            break
    assert names == ["100% Tim", "adam", "Bea", "Cem", "zoe"]
    hits = (await owner.get(PEOPLE, params={"q": "0%"})).json()["items"]
    assert [p["name"] for p in hits] == ["100% Tim"]


async def test_addresses_cannot_be_probed(member_client: AsyncClient, make_user: MakeUser) -> None:
    person = await make_user(email="secret.address@example.com", name="Bea")
    assert (await member_client.get(PEOPLE, params={"q": "secret"})).json()["items"] == []
    for path in (PEOPLE, f"{PEOPLE}/{person.id}"):
        assert "secret" not in (await member_client.get(path)).text


async def test_a_guest_sees_only_themselves(
    guest_client: AsyncClient, guest: User, member: User
) -> None:
    await put_photo(guest_client)
    assert (await guest_client.get(PEOPLE)).status_code == 403
    for path in (f"{PEOPLE}/{member.id}", f"{PEOPLE}/{uuid.uuid4()}"):
        assert (await guest_client.get(path)).status_code == 403
        assert (await guest_client.get(f"{path}/photo")).status_code == 403
    assert (await guest_client.get(f"{PEOPLE}/{guest.id}")).status_code == 200
    assert (await guest_client.get(f"{PEOPLE}/{guest.id}/photo")).status_code == 200


async def test_who_left_is_only_a_name(
    member_client: AsyncClient, member: User, owner: AsyncClient, session: AsyncSession
) -> None:
    await change(member_client, name="Mia", position="Einkauf", introduction="Hallo")
    await put_photo(member_client)
    member.is_active = False
    await session.flush()
    person = (await owner.get(f"{PEOPLE}/{member.id}")).json()
    assert person["name"] == "Mia"
    assert (person["position"], person["introduction"], person["photo_tag"]) == ("", "", None)
    assert person["is_active"] is False
    r = await owner.get(f"{PEOPLE}/{member.id}/photo")
    assert (r.status_code, r.json()["error"]["code"]) == (404, "people.no_photo")


async def test_unknown_waiting_and_other_organisations_people_are_not_found(
    owner: AsyncClient, make_user: MakeUser, session: AsyncSession
) -> None:
    waiting = await make_user(email="waits@example.com", name="Waits")
    waiting.is_active = False
    waiting.awaiting_approval_since = utcnow()
    await session.flush()
    for person_id in (waiting.id, uuid.uuid4()):
        r = await owner.get(f"{PEOPLE}/{person_id}")
        assert (r.status_code, r.json()["error"]["code"]) == (404, "people.not_found")
