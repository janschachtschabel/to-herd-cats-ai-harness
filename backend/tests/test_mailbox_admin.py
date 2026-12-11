"""The administration's mailboxes and the limits (plan M11 decision 3, task 11): an admin
(`mail.manage`) sees that mailboxes exist (ownership, host, state), never a personal
mailbox's address or label, and may disconnect one without using it; at most three per
person and per space; ten connection checks per person in ten minutes; a change at a
stale version answers 409."""

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.mail import checking
from app.modules.mail.models import MAX_PERSONAL
from app.modules.spaces.models import SpaceKind, SpaceRole
from tests.factories_dms import People
from tests.factories_mail import USER, MailStubs
from tests.factories_mailboxes import (
    ADMIN,
    _mail_stubs,
    audits,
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

ADMIN_SHOWN = {
    "id",
    "kind",
    "ownership",
    "owner_id",
    "space_id",
    "address",
    "host",
    "state",
    "pause_code",
    "last_code",
}


async def test_an_admin_lists_mailboxes_without_content_and_can_disconnect(
    people: People, mailing: MailStubs, session: AsyncSession, make_space: MakeSpace
) -> None:
    team = await make_space(SpaceKind.TEAM, members=[(people.users["alice"], SpaceRole.MODERATOR)])
    mine = await connect_imap(people.alice, mailing, label="Privat bei anna@example.test")
    ours = await connect_imap(people.alice, mailing, space_id=team.id)
    assert (await people.bob.get(ADMIN)).status_code == 403
    listed = (await people.admin.get(ADMIN, params={"limit": 1})).json()
    assert listed["next_cursor"] is not None
    rest = (await people.admin.get(ADMIN, params={"cursor": listed["next_cursor"]})).json()
    items = {b["id"]: b for b in listed["items"] + rest["items"]}
    assert set(items) == {mine["id"], ours["id"]}
    for item in items.values():
        assert set(item) == ADMIN_SHOWN
        assert item["host"] == "imap.test"
    assert items[mine["id"]]["address"] is None  # a person's address stays hers
    assert USER not in str(items[mine["id"]])
    assert items[ours["id"]]["address"] == USER
    assert items[mine["id"]]["owner_id"] == people.id("alice")
    r = await people.bob.post(f"{ADMIN}/{mine['id']}/disconnect")
    assert r.status_code == 403
    r = await people.admin.post(f"{ADMIN}/{mine['id']}/disconnect")
    assert r.status_code == 204, r.text
    assert await row(session, mine["id"]) is None
    entry = (await audits(session, "mail.disconnected"))[-1]
    assert entry.details is not None and entry.details["reason"] == "by_admin"
    assert entry.details["imap_host"] == "imap.test"
    assert USER not in str(entry.details)


async def test_at_most_three_mailboxes_per_person(people: People, mailing: MailStubs) -> None:
    for _ in range(MAX_PERSONAL):
        await connect_imap(people.alice, mailing)
    refused = await connect_imap(people.alice, mailing, expect=409)
    assert refused["error"]["code"] == "mailbox.limit"
    assert refused["error"]["details"] == {"limit": MAX_PERSONAL}


async def test_connection_checks_are_limited_per_person(people: People, mailing: MailStubs) -> None:
    box = await connect_imap(people.alice, mailing)
    for _ in range(checking.CHECK_LIMIT - 1):
        r = await people.alice.post(f"{of(box['id'])}/check")
        assert r.status_code == 200, r.text
    before = mailing.imap["tls"].state.connections
    r = await people.alice.post(f"{of(box['id'])}/check")
    assert r.status_code == 429
    assert r.json()["error"]["code"] == "mail.check_limited"
    assert int(r.headers["Retry-After"]) > 0
    refused = await connect_imap(people.alice, mailing, expect=429)  # connecting counts too
    assert refused["error"]["code"] == "mail.check_limited"
    assert mailing.imap["tls"].state.connections == before  # no server asked
    r = await people.bob.post(f"{of(box['id'])}/check")
    assert r.status_code == 404  # another person's own count, and not her mailbox


async def test_a_stale_version_answers_409(people: People, mailing: MailStubs) -> None:
    box = await connect_imap(people.alice, mailing)
    r = await people.alice.patch(of(box["id"]), json={"version": box["version"], "label": "A"})
    assert r.status_code == 200
    for r in (
        await people.alice.patch(of(box["id"]), json={"version": box["version"], "label": "B"}),
        await people.alice.delete(of(box["id"]), params={"version": box["version"]}),
        await people.alice.post(f"{of(box['id'])}/reconnect", json={"version": box["version"]}),
    ):
        assert r.status_code == 409, r.text
        assert r.json()["error"]["code"] == "mailbox.version_conflict"
        assert r.json()["error"]["details"] == {"current_version": box["version"] + 1}
