"""Connectors of the purposes `drive` and `mail` (plan M11 decisions 3 to 6, task 1):
the M8 routes treat them like unknown ids, a space's connector is in no list of shared
ones, and it is made and connected only with the space's moderate right as it is now."""

import uuid
from typing import Any
from urllib.parse import parse_qsl, urlsplit

import pytest
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import Forbidden, NotFound, ValidationFailed
from app.core.principal import Principal
from app.modules.connectors.models import Connector, ConnectorScope, Purpose
from app.modules.drive.models import DriveAccount
from app.modules.mcp_servers.models import McpServer
from app.modules.oauth.flow import FlowService
from app.modules.spaces.models import SpaceKind, SpaceRole
from app.modules.spaces.repository import SpaceRepository
from tests.factories_calendar import actor_of
from tests.factories_connectors import PERSONAL, make_connector
from tests.factories_dms import People
from tests.factories_drive_accounts import (
    _drive_stub,
    _oauth_stub,
    drive_egress,
    drive_google,
    drive_stub,
    oauth_stub,
)
from tests.factories_integrations import app_of, personal_connector, space_connector, switch_on
from tests.factories_mcp import make_server
from tests.factories_oauth import callback_for, make_oauth_client, query_of
from tests.factories_purposes import session_id_of
from tests.factories_spaces import MakeSpace, personal_space_of
from tests.support.google_drive_stub import DriveStub
from tests.support.mcp_stub import McpStub
from tests.support.oauth_stub import OAuthStub
from tests.test_connector_purposes import (
    CREATING,
    WITHOUT_IDS,
    _creating,
    _routes,
    _same_as_unknown,
)

__all__ = ["_drive_stub", "_oauth_stub", "drive_egress", "drive_google", "drive_stub", "oauth_stub"]


async def _rows(
    session: AsyncSession, people: People, stub: OAuthStub, make_space: MakeSpace
) -> dict[Purpose, dict[str, uuid.UUID]]:
    """Per purpose: a personal and a space connector and the app (`_creating`'s keys)."""
    admin = people.users["admin"]
    space = await make_space(SpaceKind.TEAM, members=[(admin, SpaceRole.MODERATOR)])
    made: dict[Purpose, dict[str, uuid.UUID]] = {}
    for purpose in (Purpose.DRIVE, Purpose.MAIL):
        app = await app_of(session, admin, stub, purpose)
        mine = await personal_connector(session, admin, purpose, app)
        if purpose == Purpose.MAIL:  # a password one, besides
            mine = await personal_connector(session, admin, purpose)
        spaces = await space_connector(session, admin, space.id, purpose, app)
        made[purpose] = {"header": mine.id, "oauth": spaces.id, "client": app.id}
    return made


async def test_every_m8_route_treats_a_drive_or_mail_connector_as_unknown(
    oauth_ready: OAuthStub,
    mcp_stub: McpStub,
    ai_people: People,
    session: AsyncSession,
    make_space: MakeSpace,
) -> None:
    await switch_on(ai_people.admin)
    made = await _rows(session, ai_people, oauth_ready, make_space)
    connectors = [v for m in made.values() for k, v in m.items() if k != "client"]
    clients = [m["client"] for m in made.values()]
    mine = {
        str((await make_connector(ai_people.admin))["id"]),
        str((await make_connector(ai_people.admin, PERSONAL, name="Eigen"))["id"]),
        str((await make_oauth_client(ai_people.admin, oauth_ready, name="Stub-App"))["id"]),
    }
    server = await make_server(ai_people.admin, mcp_stub)
    hidden = {str(v) for v in connectors + clients}
    for method, path in _routes():
        if (method, path) in WITHOUT_IDS:
            continue
        if "{connector_id}" in path:
            await _same_as_unknown(ai_people.admin, method, path, connectors)
        elif "{client_id}" in path:
            await _same_as_unknown(ai_people.admin, method, path, clients)
        elif method == "GET":
            r = await ai_people.admin.get(path, params={"limit": 100})
            assert r.status_code == 200, (path, r.text)
            listed = {item["id"] for item in r.json()["items"]}
            assert not listed & hidden, path
            assert listed & mine or path.endswith("mcp-servers"), path
        else:
            assert (method, path) in CREATING, (method, path)
    for rows in made.values():
        await _creating(ai_people, server, rows)
    for connector_id in connectors:
        row = await session.get(Connector, connector_id, populate_existing=True)
        assert row is not None and row.version == 1  # untouched


async def test_a_space_connector_is_in_no_list_of_shared_connectors(
    oauth_ready: OAuthStub,
    mcp_stub: McpStub,
    ai_people: People,
    session: AsyncSession,
    make_space: MakeSpace,
) -> None:
    await switch_on(ai_people.admin)
    made = await _rows(session, ai_people, oauth_ready, make_space)
    shared = await make_connector(ai_people.admin)
    spaces = {made[p]["oauth"] for p in made}
    r = await ai_people.admin.get("/api/ai/connectors", params={"limit": 100})
    assert [item["id"] for item in r.json()["items"]] == [shared["id"]]
    # A query without a purpose filter, as this code asks for shared ones (1.0.0 asks
    # `owner_id IS NULL`, which a space connector meets: review R1-1, documented).
    org = ai_people.users["admin"].org_id
    found = await session.scalars(
        text("SELECT id FROM connector WHERE org_id = :org AND scope = 'shared'"), {"org": org}
    )
    assert set(found) == {uuid.UUID(shared["id"])}
    # Nor can a shared MCP server name one behind the service's back (the purpose's
    # foreign key, R13a-8).
    server = await session.get(
        McpServer, uuid.UUID((await make_server(ai_people.admin, mcp_stub))["id"])
    )
    assert server is not None
    for connector_id in spaces:
        async with session.begin_nested() as nested:
            server.connector_scope, server.connector_id = "shared", connector_id
            with pytest.raises(IntegrityError) as broken:
                await session.flush()
            assert "fk_mcp_server_connector" in str(broken.value.orig)
            await nested.rollback()
        await session.refresh(server)


async def test_a_space_connector_needs_the_spaces_moderate_right_at_create_and_at_the_callback(
    people: People,
    oauth_stub: OAuthStub,
    drive_google: DriveStub,
    session: AsyncSession,
    make_space: MakeSpace,
) -> None:
    """Alice has no AI assignment: a space's Drive access asks `drive.connect` and
    `drive.moderate` in the space, nothing of AI."""
    admin, alice, bob = (people.users[n] for n in ("admin", "alice", "bob"))
    space = await make_space(SpaceKind.TEAM, members=[(alice, SpaceRole.EDITOR)])
    drive = await app_of(session, admin, oauth_stub, Purpose.DRIVE)
    with pytest.raises(Forbidden):  # the switch is off: nobody holds `drive.connect`
        await space_connector(session, alice, space.id, Purpose.DRIVE, drive)
    await switch_on(people.admin, mail=False)
    with pytest.raises(Forbidden):  # an editor does not moderate
        await space_connector(session, alice, space.id, Purpose.DRIVE, drive)
    with pytest.raises(NotFound):  # a space Bob cannot read
        await space_connector(session, bob, space.id, Purpose.DRIVE, drive)
    with pytest.raises(Forbidden):  # mail's switch stays off
        await space_connector(session, alice, space.id, Purpose.MAIL)
    with pytest.raises(ValidationFailed) as refused:  # never a personal space
        await space_connector(
            session, alice, (await personal_space_of(session, alice)).id, Purpose.DRIVE, drive
        )
    assert refused.value.code == "connector.space_invalid"
    members = SpaceRepository(session)
    await members.set_member(space.id, Principal.user(alice.id), SpaceRole.MODERATOR)
    connector = await space_connector(session, alice, space.id, Purpose.DRIVE, drive)
    assert (connector.scope, connector.space_id, connector.owner_id) == (
        ConnectorScope.SPACE,
        space.id,
        None,
    )
    # The connection it serves (task 3): the callback asks which Google account it is.
    session.add(DriveAccount(org_id=alice.org_id, space_id=space.id, connector_id=connector.id))
    await session.flush()
    flows = FlowService(session)

    async def start(user: Any) -> str:
        return await flows.start(
            await actor_of(session, user),
            await session_id_of(session, user),
            ConnectorScope.SPACE,
            connector.id,
            purpose=Purpose.DRIVE,
        )

    with pytest.raises(NotFound):  # Bob: like an unknown connector
        await start(bob)
    with pytest.raises(NotFound):  # through the M8 routes' purpose: unknown too
        await flows.start(
            await actor_of(session, alice),
            await session_id_of(session, alice),
            ConnectorScope.SPACE,
            connector.id,
        )
    url = await start(alice)
    assert {k: dict(parse_qsl(urlsplit(url).query))[k] for k in ("access_type", "prompt")} == {
        "access_type": "offline",
        "prompt": "consent",
    }
    r = await people.alice.get(callback_for(url), params=oauth_stub.state.authorize(url))
    assert urlsplit(r.headers["location"]).path == "/drive/connected"
    assert query_of(r.headers["location"]) == {
        "status": "connected",
        "connector": str(connector.id),
    }
    # No longer moderating by the time the provider answers: invalid, nothing stored.
    url = await start(alice)
    await members.set_member(space.id, Principal.user(alice.id), SpaceRole.EDITOR)
    row = await session.get(Connector, connector.id, populate_existing=True)
    assert row is not None
    kept = (row.secret_ref, row.refresh_token_ref, row.version)
    exchanges = len(oauth_stub.state.token_requests("authorization_code"))
    r = await people.alice.get(callback_for(url), params=oauth_stub.state.authorize(url))
    assert r.headers["location"] == "/drive/connected?status=invalid"
    row = await session.get(Connector, connector.id, populate_existing=True)
    assert row is not None and (row.secret_ref, row.refresh_token_ref, row.version) == kept
    assert len(oauth_stub.state.token_requests("authorization_code")) == exchanges
