"""Drive connections (plan M11 decision 3, task 3): a person connects Google Drive for
herself (`drive.connect`, the switch on) or for a team space she moderates (never a
personal space); her lists hold hers and her spaces' only; the administration sees
every connection without content and may disconnect it, never use it;
`details.candidates` names the space's before her own and never another person's. States, pauses and
endings: `test_drive_account_states.py`; two sessions and the audit on the real
database: `test_drive_account_races.py`."""

import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.access import Actor
from app.modules.drive.details import candidates
from app.modules.drive.link_models import DriveLink
from app.modules.drive.models import MAX_PERSONAL, DriveAccount
from app.modules.oauth.models import OAuthClient
from app.modules.spaces.models import SpaceKind, SpaceRole
from tests.factories_calendar import actor_of
from tests.factories_dms import People
from tests.factories_drive_accounts import (
    ACCOUNTS,
    ADMIN,
    _drive_stub,
    _oauth_stub,
    audits,
    connect,
    drive_app,
    drive_egress,
    drive_google,
    drive_stub,
    oauth_stub,
    public_url,
    row,
    space_account,
    start,
)
from tests.factories_integrations import switch_on
from tests.factories_spaces import MakeSpace, personal_space_of
from tests.support.oauth_stub import OAuthStub


async def usable_for(
    session: AsyncSession, actor: Actor, space_id: uuid.UUID | None, account_id: str | None = None
) -> list[DriveAccount]:
    """The connections `details.candidates` asks for a link (one made through the space's
    connection `account_id` when named, else one of her own)."""
    link = DriveLink(
        org_id=actor.org_id,
        space_id=space_id or uuid.uuid4(),
        via_space=account_id is not None,
        account_id=uuid.UUID(account_id) if account_id else None,
        file_id="f",
    )
    return await candidates(session, actor, link)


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

SHOWN = {"id", "label", "ownership", "space_id", "state", "pause_code", "last_code", "version"}


async def test_connecting_needs_drive_connect_and_the_switch(
    people: People, drive_app: OAuthClient, oauth_stub: OAuthStub, session: AsyncSession
) -> None:
    refused = await start(people.alice, drive_app, expect=403)
    assert refused["error"]["code"] == "auth.permission_denied"  # the switch is off
    await switch_on(people.admin, mail=False)
    refused = await start(people.gast, drive_app, expect=403)  # a guest never connects
    assert refused["error"]["code"] == "auth.permission_denied"
    started = await start(people.alice, drive_app, label="Meine Ablage")
    account = started["account"]
    assert set(account) == SHOWN  # never a token, a connector or the Google account
    assert (account["label"], account["ownership"], account["state"]) == (
        "Meine Ablage",
        "person",
        "needs_reconnect",  # until the consent comes back
    )
    assert started["authorization_url"].startswith(oauth_stub.url)
    connected = await connect(people.alice, oauth_stub, drive_app)
    assert connected.status == "connected"
    assert connected.account["label"] == "Google Drive"
    listed = (await people.alice.get(ACCOUNTS)).json()["items"]
    states = {a["id"]: a["state"] for a in listed}
    assert states == {account["id"]: "needs_reconnect", connected.account["id"]: "active"}
    stored = await row(session, connected.account["id"])
    assert stored is not None and stored.google_sub_hash is not None
    assert "permission-1" not in stored.google_sub_hash  # a keyed hash, never the id
    entry = (await audits(session, "drive.connected"))[-1]
    assert entry.details == {"ownership": "person", "first": True}
    # The switch off again: nobody connects, the lists stay.
    await switch_on(people.admin, drive=False, mail=None)
    refused = await start(people.alice, drive_app, expect=403)
    assert len((await people.alice.get(ACCOUNTS)).json()["items"]) == 2


async def test_a_person_holds_at_most_three(
    people: People, drive_app: OAuthClient, oauth_stub: OAuthStub
) -> None:
    await switch_on(people.admin, mail=False)
    for _ in range(MAX_PERSONAL):
        await start(people.alice, drive_app)
    refused = await start(people.alice, drive_app, expect=409)
    assert refused["error"]["code"] == "drive.account_limit"
    assert refused["error"]["details"] == {"limit": MAX_PERSONAL}
    await start(people.bob, drive_app)  # hers alone are counted


async def test_a_space_account_needs_drive_moderate_and_never_a_personal_space(
    people: People,
    drive_app: OAuthClient,
    oauth_stub: OAuthStub,
    session: AsyncSession,
    make_space: MakeSpace,
) -> None:
    alice, bob = people.users["alice"], people.users["bob"]
    team = await make_space(
        SpaceKind.TEAM, members=[(alice, SpaceRole.EDITOR), (bob, SpaceRole.MODERATOR)]
    )
    await switch_on(people.admin, mail=False)
    refused = await start(people.alice, drive_app, space_id=team.id, expect=403)
    assert refused["error"]["code"] == "auth.permission_denied"  # an editor
    refused = await start(people.carol, drive_app, space_id=team.id, expect=404)
    own = await personal_space_of(session, bob)
    refused = await start(people.bob, drive_app, space_id=own.id, expect=422)
    assert refused["error"]["code"] == "connector.space_invalid"
    made = await connect(people.bob, oauth_stub, drive_app, space_id=team.id)
    assert made.status == "connected"
    assert (made.account["ownership"], made.account["space_id"]) == ("space", str(team.id))
    again = await start(people.bob, drive_app, space_id=team.id, expect=409)
    assert again["error"]["code"] == "drive.account_limit"  # one per space
    shown = await people.alice.get(space_account(team.id))  # a reader sees it
    assert shown.status_code == 200 and shown.json()["state"] == "active"
    assert (await people.carol.get(space_account(team.id))).status_code == 404
    # A reader may not rename or disconnect it; its moderator may.
    url = f"{ACCOUNTS}/{made.account['id']}"
    version = shown.json()["version"]
    r = await people.alice.patch(url, json={"label": "Team", "version": version})
    assert r.status_code == 403
    r = await people.carol.delete(url, params={"version": version})
    assert (r.status_code, r.json()["error"]["code"]) == (404, "drive.account_not_found")
    r = await people.bob.patch(url, json={"label": "Team-Ablage", "version": version})
    assert r.status_code == 200 and r.json()["label"] == "Team-Ablage"


async def test_my_lists_hold_no_account_of_a_space_i_am_not_in_even_as_admin(
    people: People, drive_app: OAuthClient, oauth_stub: OAuthStub, make_space: MakeSpace
) -> None:
    bob = people.users["bob"]
    team = await make_space(SpaceKind.TEAM, members=[(bob, SpaceRole.MODERATOR)])
    await switch_on(people.admin, mail=False)
    theirs = await connect(people.bob, oauth_stub, drive_app, space_id=team.id)
    bobs = await connect(people.bob, oauth_stub, drive_app)
    mine = await connect(people.admin, oauth_stub, drive_app)
    listed = {a["id"] for a in (await people.admin.get(ACCOUNTS)).json()["items"]}
    assert listed == {mine.account["id"]}
    listed = {a["id"] for a in (await people.bob.get(ACCOUNTS)).json()["items"]}
    assert listed == {theirs.account["id"], bobs.account["id"]}
    # Another person's own connection answers like an unknown id, to an admin too.
    url = f"{ACCOUNTS}/{bobs.account['id']}"
    for client in (people.admin, people.alice):
        r = await client.patch(url, json={"label": "x", "version": 1})
        assert (r.status_code, r.json()["error"]["code"]) == (404, "drive.account_not_found")
    page = await people.bob.get(ACCOUNTS, params={"limit": 1})
    assert len(page.json()["items"]) == 1 and page.json()["next_cursor"]


async def test_candidates_order_the_space_account_before_my_own_and_never_name_anothers(
    people: People,
    drive_app: OAuthClient,
    oauth_stub: OAuthStub,
    session: AsyncSession,
    make_space: MakeSpace,
) -> None:
    alice, bob = people.users["alice"], people.users["bob"]
    team = await make_space(
        SpaceKind.TEAM, members=[(alice, SpaceRole.VIEWER), (bob, SpaceRole.MODERATOR)]
    )
    await switch_on(people.admin, mail=False)
    spaces = await connect(people.bob, oauth_stub, drive_app, space_id=team.id)
    hers = await connect(people.alice, oauth_stub, drive_app)
    waiting = await start(people.alice, drive_app)  # never consented: not usable
    await connect(people.bob, oauth_stub, drive_app)  # Bob's own: never Alice's
    actor = await actor_of(session, alice)
    found = [a.id for a in await usable_for(session, actor, team.id, spaces.account["id"])]
    assert found == [uuid.UUID(spaces.account["id"]), uuid.UUID(hers.account["id"])]
    assert uuid.UUID(waiting["account"]["id"]) not in found
    found = [a.id for a in await usable_for(session, actor, None)]
    assert found == [uuid.UUID(hers.account["id"])]
    # Carol reads nothing of the space: only her own (none).
    carol = await actor_of(session, people.users["carol"])
    assert await usable_for(session, carol, team.id, spaces.account["id"]) == []
    # A guest holds no `drive.connect`: the space's only, while she reads it.
    gast = people.users["gast"]
    assert await usable_for(session, await actor_of(session, gast), None) == []


async def test_an_admin_lists_accounts_without_content_and_can_disconnect_but_not_use_a_personal_one(
    people: People,
    drive_app: OAuthClient,
    oauth_stub: OAuthStub,
    session: AsyncSession,
    make_space: MakeSpace,
) -> None:
    bob = people.users["bob"]
    team = await make_space(SpaceKind.TEAM, members=[(bob, SpaceRole.MODERATOR)])
    await switch_on(people.admin, mail=False)
    bobs = await connect(people.bob, oauth_stub, drive_app, label="Bobs Ablage")
    await connect(people.bob, oauth_stub, drive_app, space_id=team.id)
    assert (await people.alice.get(ADMIN)).status_code == 403
    listed = (await people.admin.get(ADMIN)).json()["items"]
    assert {a["ownership"] for a in listed} == {"person", "space"}
    assert all(set(a) == SHOWN | {"owner_id"} for a in listed)
    admin = await actor_of(session, people.users["admin"])
    assert [a.id for a in await usable_for(session, admin, None)] == []  # never Bob's
    r = await people.admin.post(f"{ADMIN}/{bobs.account['id']}/disconnect")
    assert r.status_code == 204, r.text
    assert await row(session, bobs.account["id"]) is None
    entry = (await audits(session, "drive.disconnected"))[-1]
    assert entry.details == {"reason": "by_admin", "ownership": "person"}
    assert oauth_stub.state.revoked  # at Google, after the commit
    r = await people.admin.post(f"{ADMIN}/{bobs.account['id']}/disconnect")
    assert (r.status_code, r.json()["error"]["code"]) == (404, "drive.account_not_found")
