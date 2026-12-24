"""How a person presents themselves (`PATCH /api/auth/me`, `/api/auth/me/photo`): name,
position, introduction and picture, their own to change."""

import json
from pathlib import Path
from typing import Any

import pytest
from httpx import AsyncClient, Response
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.audit.models import AuditLog
from app.modules.users.models import PersonPhoto, User
from app.modules.users.photo import PHOTO_MAX_BYTES, clean

ME = "/api/auth/me"
PHOTO = "/api/auth/me/photo"
DATA = Path(__file__).parent / "data" / "people"
PORTRAIT = (DATA / "portrait.jpg").read_bytes()
PROGRESSIVE = (DATA / "progressive.jpg").read_bytes()


async def _me(client: AsyncClient) -> dict[str, Any]:
    return (await client.get(ME)).json()["user"]


async def change(client: AsyncClient, **fields: Any) -> Response:
    return await client.patch(ME, json={**fields, "version": (await _me(client))["version"]})


async def put_photo(client: AsyncClient, data: bytes = PORTRAIT) -> Response:
    version = (await _me(client))["version"]
    return await client.put(PHOTO, params={"version": version}, content=data)


async def test_a_person_introduces_themselves(member_client: AsyncClient) -> None:
    before = await _me(member_client)
    assert (before["position"], before["introduction"], before["photo_tag"]) == ("", "", None)
    r = await change(
        member_client,
        name=" Mia  Neumann ",
        position="Leiterin Einkauf\n",
        introduction="Hallo!\r\n\r\n\r\n\r\nIch kümmere mich um Lieferanten. \n",
    )
    assert r.status_code == 200, r.text
    me = await _me(member_client)
    assert me["name"] == "Mia Neumann"
    assert me["position"] == "Leiterin Einkauf"
    assert me["introduction"] == "Hallo!\n\nIch kümmere mich um Lieferanten."
    assert me["version"] == before["version"] + 1


async def test_a_guest_does_too_and_texts_can_be_cleared(guest_client: AsyncClient) -> None:
    await change(guest_client, position="Beraterin", introduction="Hallo")
    assert (await change(guest_client, position="", introduction="  ")).is_success
    me = await _me(guest_client)
    assert (me["position"], me["introduction"]) == ("", "")


@pytest.mark.parametrize(
    "fields",
    [
        {"name": ""},
        {"name": " \u202e "},
        {"name": "x" * 121},
        {"position": "x" * 121},
        {"introduction": "x" * 2001},
        # Within the limit as sent, beyond it once composed (NFC): never a 500.
        {"position": "\u0958" * 120},
    ],
)
async def test_texts_beyond_the_rules_are_refused(
    member_client: AsyncClient, fields: dict[str, str]
) -> None:
    assert (await change(member_client, **fields)).status_code == 422


async def test_controls_that_reorder_text_are_dropped(member_client: AsyncClient) -> None:
    await change(member_client, name="Mia\u202e", introduction="a\u2066b\x07c\u2028d")
    me = await _me(member_client)
    assert (me["name"], me["introduction"]) == ("Mia", "ab c\nd")


async def test_the_audit_names_what_changed_not_what_it_says(
    member_client: AsyncClient, member: User, session: AsyncSession
) -> None:
    old = member.name
    await change(member_client, name="Neu", position="GeheimeStelle", introduction="GeheimerText")
    await put_photo(member_client)
    entries = (
        await session.scalars(
            select(AuditLog).where(AuditLog.action == "user.updated").order_by(AuditLog.id)
        )
    ).all()
    assert [e.details for e in entries] == [
        {"changes": {"name": {"from": old, "to": "Neu"}}, "fields": ["introduction", "position"]},
        {"fields": ["photo"]},
    ]
    assert "Geheim" not in json.dumps([e.details for e in entries])


async def test_nothing_changed_is_no_change(
    member_client: AsyncClient, session: AsyncSession
) -> None:
    before = await _me(member_client)
    assert (await change(member_client, name=before["name"], position="")).is_success
    assert (await _me(member_client))["version"] == before["version"]
    assert await session.scalar(select(func.count()).select_from(AuditLog)) == 0


async def test_setting_replacing_and_removing_the_picture(
    member_client: AsyncClient, member: User, session: AsyncSession
) -> None:
    r = await put_photo(member_client)
    assert r.status_code == 200, r.text
    first = r.json()["user"]["photo_tag"]
    assert await session.scalar(select(PersonPhoto.data)) == clean(PORTRAIT)
    assert (await put_photo(member_client, PROGRESSIVE)).json()["user"]["photo_tag"] != first
    assert await session.scalar(select(PersonPhoto.data)) == PROGRESSIVE
    me = await _me(member_client)
    r = await member_client.delete(PHOTO, params={"version": me["version"]})
    assert r.json()["user"]["photo_tag"] is None
    assert await session.scalar(select(func.count()).select_from(PersonPhoto)) == 0
    # The session stays the same one: the answer is `/auth/me`'s.
    assert r.json()["user"]["id"] == str(member.id)


async def test_a_stale_version_keeps_the_picture(
    member_client: AsyncClient, session: AsyncSession
) -> None:
    version = (await _me(member_client))["version"]
    await put_photo(member_client)
    for r in (
        await member_client.put(PHOTO, params={"version": version}, content=PROGRESSIVE),
        await member_client.delete(PHOTO, params={"version": version}),
    ):
        assert (r.status_code, r.json()["error"]["code"]) == (409, "users.version_conflict")
    assert await session.scalar(select(PersonPhoto.data)) == clean(PORTRAIT)


@pytest.mark.parametrize(
    ("data", "status"),
    [
        (b"<svg/>", 415),
        ((DATA / "wide.jpg").read_bytes(), 422),
        (PORTRAIT + b"\0" * PHOTO_MAX_BYTES, 413),
    ],
)
async def test_what_is_no_small_jpeg_is_refused(
    member_client: AsyncClient, data: bytes, status: int
) -> None:
    assert (await put_photo(member_client, data)).status_code == status
    assert (await _me(member_client))["photo_tag"] is None
