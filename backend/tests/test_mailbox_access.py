"""Who gets a mailbox's access (plan M11 decision 3, task 11): `access.for_use` is the
one place that hands one out. A personal mailbox's is its person's alone (an admin's
request too answers like an unknown id); a team mailbox's follows the space's rights as
they are now; a mailbox that rests gives none."""

import uuid

import pytest
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.access import Action
from app.core.errors import Conflict, NotFound
from app.core.principal import Principal
from app.modules.integrations.models import IntegrationSetting
from app.modules.mail import access, ending
from app.modules.mail.models import PauseCode
from app.modules.spaces.models import SpaceKind, SpaceRole
from app.modules.spaces.repository import SpaceRepository
from tests.factories_calendar import actor_of
from tests.factories_dms import People
from tests.factories_mail import PASSWORD, USER, MailStubs
from tests.factories_mailboxes import (
    _mail_stubs,
    connect_imap,
    mail_egress,
    mail_stubs,
    mailing,
    of,
    row,
    secret_key,
)
from tests.factories_spaces import MakeSpace

__all__ = ["_mail_stubs", "mail_egress", "mail_stubs", "mailing", "secret_key"]


async def _refused(session: AsyncSession, people: People, name: str, box_id: str) -> None:
    actor = await actor_of(session, people.users[name])
    with pytest.raises(NotFound) as caught:
        await access.for_use(session, actor, uuid.UUID(box_id), Action.MAIL_READ)
    assert caught.value.code == "mailbox.not_found"


async def test_nobody_but_the_owner_gets_a_personal_mailboxs_access(
    people: People, mailing: MailStubs, session: AsyncSession
) -> None:
    box = await connect_imap(people.alice, mailing)
    actor = await actor_of(session, people.users["alice"])
    ref, given = await access.for_use(session, actor, uuid.UUID(box["id"]), Action.MAIL_READ)
    assert (ref.id, ref.kind, ref.address, ref.space_id, ref.personal) == (
        uuid.UUID(box["id"]),
        "imap",
        USER,
        None,
        True,
    )
    assert given.username == USER and given.secret is not None
    assert given.secret.get_secret_value() == PASSWORD
    assert given.imap is not None and given.imap.host == "imap.test"
    assert given.smtp is not None and given.smtp.port == mailing.smtp["tls"].port
    assert PASSWORD not in repr(given)
    for name in ("admin", "bob", "gast"):
        await _refused(session, people, name, box["id"])
        client = getattr(people, name)
        for r in (
            await client.post(f"{of(box['id'])}/check"),
            await client.patch(of(box["id"]), json={"version": 1, "label": "x"}),
            await client.delete(of(box["id"]), params={"version": 1}),
        ):
            assert r.status_code == 404, r.text
            assert r.json()["error"]["code"] == "mailbox.not_found"
    await _refused(session, people, "alice", str(uuid.uuid4()))  # an unknown id alike


async def test_a_team_mailboxs_access_follows_the_right_now(
    people: People, mailing: MailStubs, session: AsyncSession, make_space: MakeSpace
) -> None:
    alice, bob = people.users["alice"], people.users["bob"]
    team = await make_space(
        SpaceKind.TEAM, members=[(alice, SpaceRole.MODERATOR), (bob, SpaceRole.EDITOR)]
    )
    box = await connect_imap(people.alice, mailing, space_id=team.id)
    actor = await actor_of(session, bob)
    ref, given = await access.for_use(session, actor, uuid.UUID(box["id"]), Action.MAIL_SEND)
    assert (ref.space_id, ref.personal) == (team.id, False)
    assert given.secret is not None
    await SpaceRepository(session).set_member(team.id, Principal.user(bob.id), SpaceRole.VIEWER)
    await _refused(session, people, "bob", box["id"])  # a reader no longer
    await _refused(session, people, "carol", box["id"])  # never a member


async def test_a_resting_mailbox_gives_no_access(
    people: People, mailing: MailStubs, session: AsyncSession
) -> None:
    box = await connect_imap(people.alice, mailing)
    stored = await row(session, box["id"])
    assert stored is not None
    stored.state, stored.pause_code = "paused", "switch_off"
    await session.flush()
    actor = await actor_of(session, people.users["alice"])
    with pytest.raises(Conflict) as caught:
        await access.for_use(session, actor, stored.id, Action.MAIL_READ)
    assert caught.value.code == "mailbox.unavailable"
    assert caught.value.details == {"state": "paused"}
    stored.state, stored.pause_code, stored.connector_id = "active", None, None
    await session.flush()
    with pytest.raises(Conflict) as caught:
        await access.for_use(session, actor, stored.id, Action.MAIL_READ)
    assert caught.value.details == {"state": "needs_reconnect"}


async def test_a_guest_gets_no_access_to_her_own_mailbox(
    people: People, mailing: MailStubs, session: AsyncSession
) -> None:
    """`mail.connect` (active non-guests while mail is on) is needed to use one's own
    mailbox, as Drive's `details.candidates` asks `drive.connect` (review R11-5); disconnecting
    it stays hers."""
    box = await connect_imap(people.alice, mailing)
    url = f"/api/admin/users/{people.id('alice')}"
    version = people.users["alice"].version
    r = await people.admin.patch(url, json={"system_role": "guest", "version": version})
    assert r.status_code == 200, r.text
    await _refused(session, people, "alice", box["id"])
    r = await people.alice.delete(of(box["id"]), params={"version": 1})
    assert r.status_code == 204, r.text


async def test_a_persons_pause_holds_a_switch_row_made_for_it(
    people: People, mailing: MailStubs, session: AsyncSession
) -> None:
    """Without an `integration_setting` row the person's pause makes it and holds it
    (as Drive's, review R3-1, R11-6): a switch turned meanwhile waits for it."""
    await connect_imap(people.alice, mailing)
    org_id = people.users["alice"].org_id
    await session.execute(delete(IntegrationSetting).where(IntegrationSetting.org_id == org_id))
    actor = await actor_of(session, people.users["admin"])
    await ending.pause(
        session, actor, PauseCode.USER_DEACTIVATED, owner_id=people.users["alice"].id
    )
    made = await session.scalar(
        select(IntegrationSetting).where(IntegrationSetting.org_id == org_id)
    )
    assert made is not None and made.version == 1 and made.mail_enabled is False
