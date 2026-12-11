"""A Drive connection's state over its life (plan M11 decisions 3, 5 and 25, task 3):
Google refusing it turns it `needs_reconnect` and tells its owner or the space's
moderators once; the switch and a person's deactivation pause it and resume only what
they paused; a connector gone with its app reads as `needs_reconnect`; a space's end
revokes its tokens at Google first. Connecting again and disconnecting:
`test_drive_account_reconnect.py`."""

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import run_after_commit
from app.modules.connectors.models import Connector, Purpose
from app.modules.drive import ending, notifications
from app.modules.drive.models import DriveAccount
from app.modules.messaging.notification_models import Notification, NotificationReason
from app.modules.oauth.clients import ClientService
from app.modules.oauth.models import OAuthClient
from app.modules.oauth.schemas import ClientUpdate
from app.modules.spaces.models import Space, SpaceKind, SpaceRole
from tests.factories_calendar import actor_of
from tests.factories_dms import People
from tests.factories_drive_accounts import (
    ACCOUNTS,
    _drive_stub,
    _oauth_stub,
    audits,
    connect,
    consent,
    drive_app,
    drive_egress,
    drive_google,
    drive_stub,
    oauth_stub,
    public_url,
    row,
    start,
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

REFUSED = "google.not_authorized"


async def _told(session: AsyncSession, account_id: object) -> list[object]:
    found = await session.scalars(
        select(Notification.user_id).where(
            Notification.drive_account_id == account_id,
            Notification.reason == NotificationReason.DRIVE_RECONNECT,
        )
    )
    return sorted(found, key=str)


async def _state(client: object, account_id: str) -> dict[str, object]:
    items = (await client.get(ACCOUNTS)).json()["items"]  # type: ignore[attr-defined]
    found: dict[str, object] = next(a for a in items if a["id"] == account_id)
    return found


async def test_a_refused_grant_turns_needs_reconnect_and_tells_the_owner_or_the_moderators_once(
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
            (alice, SpaceRole.VIEWER),
            (bob, SpaceRole.MODERATOR),
            (carol, SpaceRole.MODERATOR),
        ],
    )
    await switch_on(people.admin, mail=False)
    hers = await connect(people.alice, oauth_stub, drive_app)
    spaces = await connect(people.bob, oauth_stub, drive_app, space_id=team.id)
    org = alice.org_id
    for made, told in ((hers, [alice.id]), (spaces, sorted([bob.id, carol.id], key=str))):
        account_id = made.account["id"]
        assert await notifications.access_refused(session, org, account_id, REFUSED)
        assert not await notifications.access_refused(session, org, account_id, REFUSED)
        assert await _told(session, account_id) == told  # once each
        stored = await row(session, account_id)
        assert stored is not None
        assert (stored.shown_state, stored.last_code) == ("needs_reconnect", REFUSED)
    entries = (await people.bob.get("/api/activity")).json()["items"]
    drive = [e for e in entries if e["reason"] == "drive_reconnect"]
    assert [e["drive_account"]["id"] for e in drive] == [spaces.account["id"]]
    assert drive[0]["drive_account"]["state"] == "needs_reconnect"
    alices = (await people.alice.get("/api/activity")).json()["items"]
    assert [e["drive_account"]["id"] for e in alices if e["drive_account"]] == [
        hers.account["id"]
    ]  # a viewer of the space is not told of its connection
    # Connected again, it is active and forgets the refusal.
    version = (await _state(people.alice, hers.account["id"]))["version"]
    r = await people.alice.post(
        f"{ACCOUNTS}/{hers.account['id']}/reconnect", json={"version": version}
    )
    assert r.status_code == 200, r.text
    assert await consent(people.alice, oauth_stub, r.json()["authorization_url"]) == "connected"
    shown = await _state(people.alice, hers.account["id"])
    assert (shown["state"], shown["last_code"]) == ("active", None)


async def test_switching_drive_on_again_resumes_only_what_the_switch_paused(
    people: People, drive_app: OAuthClient, oauth_stub: OAuthStub, session: AsyncSession
) -> None:
    await switch_on(people.admin, mail=False)
    alices = await connect(people.alice, oauth_stub, drive_app)
    waiting = (await start(people.alice, drive_app))["account"]  # no consent yet
    bobs = await connect(people.bob, oauth_stub, drive_app)
    r = await people.admin.post(f"/api/admin/users/{people.id('bob')}/deactivate")
    assert r.status_code == 204, r.text
    await switch_on(people.admin, drive=False, mail=None)
    for account_id in (alices.account["id"], waiting["id"]):
        shown = await _state(people.alice, account_id)
        assert (shown["state"], shown["pause_code"]) == ("paused", "switch_off")
    stored = await row(session, bobs.account["id"])
    assert stored is not None and (stored.state, stored.pause_code) == (
        "paused",
        "user_deactivated",  # her own pause stays hers
    )
    entry = (await audits(session, "drive.paused"))[-1]
    assert entry.details is not None and entry.details["reason"] == "switch_off"
    assert entry.details["count"] == 2
    await switch_on(people.admin, drive=True, mail=None)
    assert (await _state(people.alice, alices.account["id"]))["state"] == "active"
    assert (await _state(people.alice, waiting["id"]))["state"] == "needs_reconnect"
    stored = await row(session, bobs.account["id"])
    assert stored is not None and stored.pause_code == "user_deactivated"
    # Reactivated while the switch is off, hers waits for the switch.
    await switch_on(people.admin, drive=False, mail=None)
    r = await people.admin.post(f"/api/admin/users/{people.id('bob')}/reactivate")
    assert r.status_code == 204, r.text
    stored = await row(session, bobs.account["id"])
    assert stored is not None and stored.pause_code == "switch_off"
    await switch_on(people.admin, drive=True, mail=None)
    stored = await row(session, bobs.account["id"])
    assert stored is not None and (stored.state, stored.pause_code) == ("active", None)


async def test_deactivating_a_person_pauses_hers(
    people: People, drive_app: OAuthClient, oauth_stub: OAuthStub, session: AsyncSession
) -> None:
    await switch_on(people.admin, mail=False)
    bobs = await connect(people.bob, oauth_stub, drive_app)
    alices = await connect(people.alice, oauth_stub, drive_app)
    r = await people.admin.post(f"/api/admin/users/{people.id('bob')}/deactivate")
    assert r.status_code == 204, r.text
    stored = await row(session, bobs.account["id"])
    assert stored is not None and (stored.shown_state, stored.pause_code) == (
        "paused",
        "user_deactivated",
    )
    assert (await _state(people.alice, alices.account["id"]))["state"] == "active"
    entry = (await audits(session, "drive.paused"))[-1]
    assert entry.target_id == people.users["bob"].id
    assert entry.details == {
        "reason": "user_deactivated",
        "count": 1,
        "ids": [bobs.account["id"]],
    }
    r = await people.admin.post(f"/api/admin/users/{people.id('bob')}/reactivate")
    assert r.status_code == 204, r.text
    stored = await row(session, bobs.account["id"])
    assert stored is not None and (stored.shown_state, stored.pause_code) == ("active", None)
    assert (await audits(session, "drive.resumed"))[-1].details == {
        "reason": "user_deactivated",
        "count": 1,
        "ids": [bobs.account["id"]],
    }


async def test_a_removed_connector_reads_as_needs_reconnect(
    people: People, drive_app: OAuthClient, oauth_stub: OAuthStub, session: AsyncSession
) -> None:
    await switch_on(people.admin, mail=False)
    alices = await connect(people.alice, oauth_stub, drive_app)
    waiting = (await start(people.bob, drive_app))["account"]
    admin = await actor_of(session, people.users["admin"])
    client = ClientService(session, Purpose.DRIVE)
    await client.update(
        admin,
        drive_app.id,
        ClientUpdate(version=drive_app.version, token_endpoint=f"{oauth_stub.url}/token2"),
    )
    shown = await _state(people.alice, alices.account["id"])
    assert (shown["state"], shown["last_code"]) == ("needs_reconnect", "drive.access_lost")
    stored = await row(session, alices.account["id"])
    assert stored is not None and stored.connector_id is None
    assert await _told(session, alices.account["id"]) == [people.users["alice"].id]
    assert await _told(session, waiting["id"]) == []  # it was not usable: nobody told
    assert await session.scalar(select(func.count()).select_from(Connector)) == 0
    # "Neu verbinden" needs the app now and makes a new access through it.
    url = f"{ACCOUNTS}/{alices.account['id']}/reconnect"
    r = await people.alice.post(url, json={"version": shown["version"]})
    assert (r.status_code, r.json()["error"]["code"]) == (422, "drive.app_required")
    r = await people.alice.post(
        url, json={"version": shown["version"], "oauth_client_id": str(drive_app.id)}
    )
    assert r.status_code == 200, r.text
    assert r.json()["account"]["id"] == alices.account["id"]


async def test_deleting_a_space_revokes_at_google_first(
    people: People,
    drive_app: OAuthClient,
    oauth_stub: OAuthStub,
    session: AsyncSession,
    make_space: MakeSpace,
) -> None:
    bob = people.users["bob"]
    team = await make_space(SpaceKind.TEAM, members=[(bob, SpaceRole.MODERATOR)])
    await switch_on(people.admin, mail=False)
    spaces = await connect(people.bob, oauth_stub, drive_app, space_id=team.id)
    await connect(people.bob, oauth_stub, drive_app)  # Bob's own stays
    issued = list(oauth_stub.state.issued)
    await ending.end_space(session, await actor_of(session, people.users["admin"]), team.id)
    await session.delete(await session.get(Space, team.id))
    await session.flush()
    await run_after_commit(session)
    assert issued[0] in oauth_stub.state.revoked  # the space's access token
    assert issued[1] not in oauth_stub.state.revoked  # Bob's own
    assert await row(session, spaces.account["id"]) is None
    assert await session.scalar(select(func.count()).select_from(DriveAccount)) == 1
    entry = (await audits(session, "drive.disconnected"))[-1]
    assert entry.details == {
        "reason": "space_deleted",
        "ownership": "space",
        "space_id": str(team.id),
    }
