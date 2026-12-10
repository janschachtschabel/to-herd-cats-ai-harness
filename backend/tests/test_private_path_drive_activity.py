"""The private path of a Drive connection's notice (plan M11 decision 25, task 3): the
activity lists `drive_reconnect` to the connection's owner, or to the people who
moderate its space now, and to nobody else (an admin outside the space neither); the
entry names the connection's label, state and space, never a token, a connector, the
Google account or its hash."""

import json

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.principal import Principal
from app.modules.connectors.models import Connector
from app.modules.drive import notifications
from app.modules.drive.models import DriveAccount
from app.modules.oauth.models import OAuthClient
from app.modules.spaces.models import SpaceKind, SpaceRole
from app.modules.spaces.repository import SpaceRepository
from tests.factories_dms import People
from tests.factories_drive_accounts import (
    _drive_stub,
    _oauth_stub,
    connect,
    drive_app,
    drive_egress,
    drive_google,
    drive_stub,
    oauth_stub,
    public_url,
)
from tests.factories_integrations import switch_on
from tests.factories_spaces import MakeSpace
from tests.support.oauth_stub import OAuthStub

__all__ = [
    "_drive_stub",
    "_oauth_stub",
    "drive_app",
    "drive_egress",
    "drive_google",
    "drive_stub",
    "oauth_stub",
    "public_url",
]


async def _drive_entries(client: object) -> list[dict[str, object]]:
    r = await client.get("/api/activity", params={"include_done": True})  # type: ignore[attr-defined]
    assert r.status_code == 200, r.text
    return [e for e in r.json()["items"] if e["reason"] == "drive_reconnect"]


async def test_only_the_owner_or_the_spaces_moderators_now_see_the_notice(
    people: People,
    drive_app: OAuthClient,
    oauth_stub: OAuthStub,
    session: AsyncSession,
    make_space: MakeSpace,
) -> None:
    alice, bob, carol = (people.users[n] for n in ("alice", "bob", "carol"))
    team = await make_space(
        SpaceKind.TEAM,
        members=[
            (alice, SpaceRole.EDITOR),
            (bob, SpaceRole.MODERATOR),
            (carol, SpaceRole.MODERATOR),
        ],
    )
    await switch_on(people.admin, mail=False)
    spaces = await connect(people.bob, oauth_stub, drive_app, space_id=team.id, label="Team")
    hers = await connect(people.alice, oauth_stub, drive_app, label="Privat")
    for made in (spaces, hers):
        assert await notifications.access_refused(
            session, alice.org_id, made.account["id"], "google.not_authorized"
        )
    stored = {
        a.id: a
        for a in await session.scalars(
            select(DriveAccount).where(DriveAccount.org_id == alice.org_id)
        )
    }
    secrets = [a.google_sub_hash for a in stored.values()]
    for connector in await session.scalars(select(Connector)):
        secrets += [str(connector.id), connector.secret_ref, connector.refresh_token_ref]
    secrets += ["permission-1", *oauth_stub.state.issued]
    seen = {
        name: await _drive_entries(getattr(people, name))
        for name in ("alice", "bob", "carol", "gast", "admin")
    }
    assert [e["drive_account"]["id"] for e in seen["alice"]] == [hers.account["id"]]  # type: ignore[index]
    for name in ("bob", "carol"):
        assert [e["drive_account"]["id"] for e in seen[name]] == [spaces.account["id"]]  # type: ignore[index]
    assert seen["gast"] == [] and seen["admin"] == []
    assert seen["bob"][0]["drive_account"] == {
        "id": spaces.account["id"],
        "label": "Team",
        "space_id": str(team.id),
        "state": "needs_reconnect",
    }
    text = json.dumps(seen)
    for secret in secrets:
        if secret:
            assert secret not in text
    # Carol no longer moderates: the notice is no longer hers.
    await SpaceRepository(session).set_member(team.id, Principal.user(carol.id), SpaceRole.EDITOR)
    assert await _drive_entries(people.carol) == []
    assert len(await _drive_entries(people.bob)) == 1
    # Disconnected, it goes with its connection.
    version = next(
        a["version"]
        for a in (await people.bob.get("/api/drive/accounts")).json()["items"]
        if a["id"] == spaces.account["id"]
    )
    r = await people.bob.delete(
        f"/api/drive/accounts/{spaces.account['id']}", params={"version": version}
    )
    assert r.status_code == 204, r.text
    assert await _drive_entries(people.bob) == []
