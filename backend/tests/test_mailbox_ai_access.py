"""The owner lets her agents read her personal mailbox (plan M11 decision 19, task 18):
`ai_access` in `PATCH /api/mailboxes/{id}`, default off, only on a personal mailbox,
only by its owner (anyone else, an admin too, 404), at `version`, audited by name."""

from sqlalchemy.ext.asyncio import AsyncSession

from tests.factories_dms import People
from tests.factories_mailboxes import audits, connect_imap, of, row
from tests.factories_takeover import (
    Taking,
    _mail_stubs,
    mail_egress,
    mail_stubs,
    mailing,
    secret_key,
    taking,
)

__all__ = ["_mail_stubs", "mail_egress", "mail_stubs", "mailing", "secret_key", "taking"]


async def test_the_owner_switches_ai_access_on_her_personal_mailbox(
    people: People, taking: Taking, session: AsyncSession
) -> None:
    box = await connect_imap(people.alice, taking.box.stubs)
    assert box["ai_access"] is False
    r = await people.alice.patch(of(box["id"]), json={"version": box["version"], "ai_access": True})
    assert r.status_code == 200, r.text
    shown = r.json()
    assert shown["ai_access"] is True and shown["version"] == box["version"] + 1
    stored = await row(session, box["id"])
    assert stored is not None and stored.ai_access is True
    assert (await audits(session, "mail.changed"))[-1].details == {"fields": ["ai_access"]}
    stale = await people.alice.patch(
        of(box["id"]), json={"version": box["version"], "ai_access": False}
    )
    assert stale.status_code == 409, stale.text
    for other in (people.admin, people.bob):
        r = await other.patch(of(box["id"]), json={"version": shown["version"], "ai_access": False})
        assert r.status_code == 404, r.text
    off = await people.alice.patch(
        of(box["id"]), json={"version": shown["version"], "ai_access": False}
    )
    assert off.status_code == 200 and off.json()["ai_access"] is False


async def test_ai_access_cannot_be_set_on_a_team_mailbox(
    people: People, taking: Taking, session: AsyncSession
) -> None:
    stored = await row(session, taking.box.id)
    assert stored is not None
    r = await people.alice.patch(
        of(taking.box.id), json={"version": stored.version, "ai_access": True}
    )
    assert r.status_code == 422, r.text
    assert r.json()["error"]["code"] == "mailbox.ai_access_personal_only"
    stored = await row(session, taking.box.id)
    assert stored is not None and stored.ai_access is False
