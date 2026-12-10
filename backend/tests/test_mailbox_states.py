"""A mailbox's state (plan M11 decisions 3 and 5, task 11): a pause has its reason; the
switch on again resumes only what the switch paused, a person's reactivation only
what her deactivation paused, "Prüfen" or a new connection what failures paused; a
mailbox whose connector went reads `needs_reconnect` until it is connected again."""

from sqlalchemy import delete
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.connectors.models import Connector
from app.modules.mail.models import MailboxState, PauseCode
from tests.factories_dms import People
from tests.factories_integrations import switch_on
from tests.factories_mail import PASSWORD, MailStubs
from tests.factories_mailboxes import (
    MAILBOXES,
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

__all__ = ["_mail_stubs", "mail_egress", "mail_stubs", "mailing", "secret_key"]


async def _states(session: AsyncSession, *ids: str) -> list[tuple[str, str | None]]:
    found = []
    for mailbox_id in ids:
        stored = await row(session, mailbox_id)
        assert stored is not None
        found.append((stored.shown_state.value, stored.pause_code))
    return found


async def test_switching_mail_on_again_resumes_only_what_the_switch_paused(
    people: People, mailing: MailStubs, session: AsyncSession
) -> None:
    plain = await connect_imap(people.alice, mailing)
    failed = await connect_imap(people.alice, mailing)
    bobs = await connect_imap(people.bob, mailing)
    stored = await row(session, failed["id"])
    assert stored is not None
    stored.state, stored.pause_code = MailboxState.PAUSED, PauseCode.FAILURES
    await session.flush()
    await switch_on(people.admin, drive=None, mail=False)
    assert await _states(session, plain["id"], failed["id"], bobs["id"]) == [
        ("paused", "switch_off"),
        ("paused", "failures"),  # its own reason stays
        ("paused", "switch_off"),
    ]
    r = await people.alice.post(f"{of(plain['id'])}/check")
    assert r.status_code == 409 and r.json()["error"]["code"] == "mailbox.paused"
    r = await people.admin.post(f"/api/admin/users/{people.id('bob')}/deactivate")
    assert r.status_code == 204, r.text
    await switch_on(people.admin, drive=None, mail=True)
    assert await _states(session, plain["id"], failed["id"], bobs["id"]) == [
        ("active", None),
        ("paused", "failures"),
        ("paused", "user_deactivated"),  # her deactivation took the switch's pause over
    ]
    paused = (await audits(session, "mail.paused"))[0].details or {}
    assert (paused["reason"], paused["count"]) == ("switch_off", 2)
    r = await people.admin.post(f"/api/admin/users/{people.id('bob')}/reactivate")
    assert r.status_code == 204, r.text
    assert await _states(session, bobs["id"]) == [("active", None)]
    r = await people.alice.post(f"{of(failed['id'])}/check")  # "Prüfen" resumes failures
    assert r.status_code == 200, r.text
    assert (r.json()["state"], r.json()["pause_code"]) == ("active", None)


async def test_a_person_reactivated_while_the_switch_is_off_rests_by_the_switch(
    people: People, mailing: MailStubs, session: AsyncSession
) -> None:
    bobs = await connect_imap(people.bob, mailing)
    await people.admin.post(f"/api/admin/users/{people.id('bob')}/deactivate")
    await switch_on(people.admin, drive=None, mail=False)
    assert await _states(session, bobs["id"]) == [("paused", "user_deactivated")]
    await people.admin.post(f"/api/admin/users/{people.id('bob')}/reactivate")
    assert await _states(session, bobs["id"]) == [("paused", "switch_off")]
    await switch_on(people.admin, drive=None, mail=True)
    assert await _states(session, bobs["id"]) == [("active", None)]


async def test_a_removed_connector_reads_as_needs_reconnect(
    people: People, mailing: MailStubs, session: AsyncSession
) -> None:
    box = await connect_imap(people.alice, mailing)
    stored = await row(session, box["id"])
    assert stored is not None and stored.connector_id is not None
    await session.execute(delete(Connector).where(Connector.id == stored.connector_id))
    session.expire_all()  # the database set it NULL (`ON DELETE SET NULL`)
    listed = (await people.alice.get(MAILBOXES)).json()["items"]
    assert listed[0]["state"] == "needs_reconnect"
    r = await people.alice.post(f"{of(box['id'])}/check")
    assert r.status_code == 409 and r.json()["error"]["code"] == "mailbox.needs_reconnect"
    r = await people.alice.post(
        f"{of(box['id'])}/reconnect", json={"version": listed[0]["version"], "password": PASSWORD}
    )
    assert r.status_code == 200, r.text
    assert r.json()["mailbox"]["state"] == "active"
    assert await _states(session, box["id"]) == [("active", None)]


async def test_a_refused_password_turns_needs_reconnect_and_other_failures_only_say_so(
    people: People, mailing: MailStubs, session: AsyncSession
) -> None:
    box = await connect_imap(people.alice, mailing)
    mailing.imap["tls"].state.modes.add("flood")
    r = await people.alice.post(f"{of(box['id'])}/check")
    assert r.status_code == 200, r.text
    checked = r.json()
    assert (checked["state"], checked["last_code"]) == ("active", "mail.protocol")
    assert checked["version"] == box["version"]  # a failure is told, nothing changed
    mailing.imap["tls"].state.modes.discard("flood")
    del mailing.imap["tls"].state.users["anna@example.test"]
    r = await people.alice.post(f"{of(box['id'])}/check")
    checked = r.json()
    assert (checked["state"], checked["last_code"]) == ("needs_reconnect", "mail.auth_failed")
    assert checked["version"] == box["version"] + 1
    r = await people.alice.post(f"{of(box['id'])}/check")  # asking again still asks
    assert r.json()["last_code"] == "mail.auth_failed"
