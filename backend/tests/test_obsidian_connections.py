"""Connecting an Obsidian vault with a space (spec 2026-12-25-obsidian): one's own keys,
made while the organisation's switch is on, each for one space; only the hash is stored.
A key ends when it is revoked, with its person and with the switch."""

import hashlib
import uuid
from typing import Any

import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.modules.audit.models import AuditLog
from app.modules.obsidian import auth
from app.modules.obsidian.models import MAX_PER_PERSON, ObsidianConnection
from tests.conftest import MakeClient
from tests.factories_calendar import logged_in
from tests.factories_obsidian import (
    CONNECTIONS,
    Connected,
    Plugin,
    code_of,
    connect,
    connected,
    obsidian_on,
)
from tests.factories_totp import enroll
from tests.factories_wiki import Wiki
from tests.support.clock import SettableClock

__all__ = ["connected"]


async def _audits(session: AsyncSession, action: str) -> list[AuditLog]:
    return list(await session.scalars(select(AuditLog).where(AuditLog.action == action)))


async def _permissions(client: AsyncClient) -> set[str]:
    return set((await client.get("/api/auth/me")).json()["permissions"])


async def test_connecting_follows_the_organisations_switch(
    wiki: Wiki, owner: AsyncClient, guest_client: AsyncClient
) -> None:
    body = {"space_id": wiki.space_id, "name": "Laptop"}
    assert "obsidian.connect" not in await _permissions(wiki.editor)  # off by default
    refused = await wiki.editor.post(CONNECTIONS, json=body)
    assert code_of(refused) == (403, "auth.permission_denied")
    await obsidian_on(owner)
    assert "obsidian.connect" in await _permissions(wiki.editor)
    assert "obsidian.connect" not in await _permissions(guest_client)  # guests never
    assert (await connect(wiki.editor, wiki.space.id))["space_id"] == wiki.space_id


async def test_only_the_hash_is_stored(connected: Connected, session: AsyncSession) -> None:
    made = dict(connected.connection)
    secret = made.pop("secret")
    assert secret.startswith("herd_obs_") and len(secret) > 40
    assert made["name"] == "Laptop" and made["space_name"] == connected.space.name
    assert made["last_used_at"] is None and made["revoked_at"] is None
    row = (await session.scalars(select(ObsidianConnection))).one()
    assert row.token_hash == hashlib.sha256(secret.encode()).digest()
    listed = (await connected.person.get(CONNECTIONS)).json()
    assert listed == {"items": [made], "next_cursor": None}  # never the clear text again
    [created] = await _audits(session, "obsidian_connection.created")
    assert created.target_id == row.id
    assert created.details == {"space_id": str(connected.space.id)}


async def test_only_a_space_one_belongs_to_can_be_connected(wiki: Wiki, owner: AsyncClient) -> None:
    await obsidian_on(owner)
    for client in (wiki.outsider, wiki.admin):  # an admin's reach is no membership
        for space_id in (wiki.space_id, str(uuid.uuid4())):
            r = await client.post(CONNECTIONS, json={"space_id": space_id, "name": "x"})
            assert code_of(r) == (404, "space.not_found")


async def test_connecting_needs_the_second_factor(
    wiki: Wiki, owner: AsyncClient, totp_time: SettableClock
) -> None:
    await obsidian_on(owner)
    enrolled = await enroll(wiki.editor, totp_time)
    body: dict[str, Any] = {"space_id": wiki.space_id, "name": "x"}
    r = await wiki.editor.post(CONNECTIONS, json=body)
    assert code_of(r) == (403, "auth.second_factor_required")
    made = await connect(wiki.editor, wiki.space.id, second_factor_code=enrolled.next_code())
    assert made["secret"].startswith("herd_obs_")


async def test_a_person_holds_at_most_ten(connected: Connected) -> None:
    for _ in range(MAX_PER_PERSON - 1):
        last = await connect(connected.person, connected.space.id)
    body = {"space_id": str(connected.space.id), "name": "x"}
    r = await connected.person.post(CONNECTIONS, json=body)
    assert code_of(r) == (409, "obsidian.connection_limit")
    assert (await connected.person.delete(f"{CONNECTIONS}/{last['id']}")).status_code == 204
    await connect(connected.person, connected.space.id)  # a revoked one no longer counts


async def test_the_list_is_paged_newest_first(connected: Connected) -> None:
    second = await connect(connected.person, connected.space.id)
    first = (await connected.person.get(CONNECTIONS, params={"limit": 1})).json()
    assert [c["id"] for c in first["items"]] == [second["id"]]
    params = {"limit": 1, "cursor": first["next_cursor"]}
    rest = (await connected.person.get(CONNECTIONS, params=params)).json()
    assert [c["id"] for c in rest["items"]] == [connected.connection["id"]]
    assert rest["next_cursor"] is None


async def test_revoking_ends_a_key_once_and_only_ones_own(
    connected: Connected, session: AsyncSession, owner: AsyncClient
) -> None:
    path = f"{CONNECTIONS}/{connected.id}"
    for stranger in (connected.wiki.editor, owner):
        assert code_of(await stranger.delete(path)) == (404, "obsidian.connection_not_found")
        assert (await stranger.get(CONNECTIONS)).json()["items"] == []
    assert (await connected.plugin.call("GET")).status_code == 200
    for _ in range(2):  # idempotent
        assert (await connected.person.delete(path)).status_code == 204
    assert code_of(await connected.plugin.call("GET")) == (401, "obsidian.key_invalid")
    [listed] = (await connected.person.get(CONNECTIONS)).json()["items"]
    assert listed["revoked_at"] is not None and listed["last_used_at"] is not None
    assert len(await _audits(session, "obsidian_connection.revoked")) == 1


async def test_switching_off_ends_every_key(
    connected: Connected, session: AsyncSession, owner: AsyncClient
) -> None:
    await obsidian_on(owner, False)
    assert code_of(await connected.plugin.call("GET")) == (401, "obsidian.key_invalid")
    await obsidian_on(owner)  # no key comes back with the switch
    assert code_of(await connected.plugin.call("GET")) == (401, "obsidian.key_invalid")
    [ended] = await _audits(session, "obsidian_connection.ended")
    assert ended.details == {"reason": "switch_off", "count": 1}


@pytest.mark.parametrize("how", ["deactivated", "guest"])
async def test_a_key_ends_with_its_person(
    connected: Connected, session: AsyncSession, owner: AsyncClient, how: str
) -> None:
    user = connected.wiki.users["moderator"]
    if how == "guest":
        r = await owner.patch(
            f"/api/admin/users/{user.id}", json={"system_role": "guest", "version": user.version}
        )
    else:
        r = await owner.post(f"/api/admin/users/{user.id}/deactivate")
    assert r.is_success, r.text
    assert code_of(await connected.plugin.call("GET")) == (401, "obsidian.key_invalid")
    [ended] = await _audits(session, "obsidian_connection.ended")
    assert ended.target_id == user.id
    assert ended.details == {
        "reason": "role_guest" if how == "guest" else "user_deactivated",
        "count": 1,
        "connection_ids": [str(connected.id)],
    }


async def test_every_refused_key_answers_alike(connected: Connected, client: AsyncClient) -> None:
    gone = await connect(connected.person, connected.space.id)
    await connected.person.delete(f"{CONNECTIONS}/{gone['id']}")
    wrong = [
        await Plugin(client, key).call("GET")
        for key in ("", "herd_obs_guess", "herd_cal_x", gone["secret"])
    ]
    wrong.append(await client.get("/api/obsidian/vault"))  # no header
    wrong.append(await client.get("/api/obsidian/vault", headers={"Authorization": "Basic eDp5"}))
    # A session is no key, and a key opens nothing but the vault.
    wrong.append(await connected.person.get("/api/obsidian/vault"))
    assert {code_of(r) for r in wrong} == {(401, "obsidian.key_invalid")}
    assert len({r.json()["error"]["message"] for r in wrong}) == 1
    key = {"Authorization": f"Bearer {connected.plugin.key}"}
    assert (await client.get("/api/auth/me", headers=key)).status_code == 401
    assert (await client.get(CONNECTIONS, headers=key)).status_code == 401


async def test_guessing_keys_is_slowed_down(connected: Connected, client: AsyncClient) -> None:
    limit = get_settings().login_ip_rate_limit_per_minute
    for _ in range(limit):
        await Plugin(client, "herd_obs_guess").call("GET")
    refused = await Plugin(client, "herd_obs_guess").call("GET")
    assert code_of(refused) == (429, "obsidian.limited")
    assert int(refused.headers["Retry-After"]) > 0


async def test_a_key_has_a_limit_of_its_own(
    connected: Connected, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(auth, "CALLS_PER_MINUTE", 2)
    for _ in range(2):
        assert (await connected.plugin.call("GET")).status_code == 200
    refused = await connected.plugin.call("GET")
    assert code_of(refused) == (429, "obsidian.limited")
    assert 0 < int(refused.headers["Retry-After"]) <= 60
    other = await connect(connected.person, connected.space.id)
    assert (await Plugin(connected.plugin.client, other["secret"]).call("GET")).status_code == 200


async def test_a_persons_own_space_can_be_connected(
    wiki: Wiki, owner: AsyncClient, make_client: MakeClient, client: AsyncClient
) -> None:
    await obsidian_on(owner)
    person = await logged_in(make_client, wiki.users["viewer"])
    spaces = (await person.get("/api/spaces")).json()["items"]
    own = next(s for s in spaces if s["kind"] == "personal")
    made = await connect(person, own["id"])
    found = (await Plugin(client, made["secret"]).call("GET")).json()
    assert found["space"] == {"id": own["id"], "name": own["name"]} and found["can_write"] is True
