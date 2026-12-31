"""Mailboxes (plan M11 decision 3, task 11): a person connects an IMAP mailbox for
herself (`mail.connect`, the switch on) or for a team space she moderates (never a
personal space); the servers are asked before anything is stored; the password is kept
`enc:` in its connector and shown nowhere; the address is fixed; a new route needs the
password again and raises `route_version`. Access: `test_mailbox_access.py`; states,
pauses and endings: `test_mailbox_states.py`; the administration and the limits:
`test_mailbox_admin.py`; two sessions and the audit on the real database:
`test_mailbox_races.py`."""

import logging

import pytest
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.connectors.models import AuthKind, Connector, Purpose
from app.modules.mail.models import Mailbox
from app.modules.spaces.models import SpaceKind, SpaceRole
from tests.factories_dms import People
from tests.factories_mail import PASSWORD, MailStubs
from tests.factories_mailboxes import (
    MAILBOXES,
    _mail_stubs,
    audits,
    connect_imap,
    connector_of,
    mail_egress,
    mail_stubs,
    mailing,
    of,
    row,
    secret_key,
)
from tests.factories_spaces import MakeSpace, personal_space_of

__all__ = ["_mail_stubs", "mail_egress", "mail_stubs", "mailing", "secret_key"]

SHOWN = {
    "id",
    "kind",
    "address",
    "label",
    "ownership",
    "space_id",
    "username",
    "imap_host",
    "imap_port",
    "imap_security",
    "smtp_host",
    "smtp_port",
    "smtp_security",
    "file_sent",
    "state",
    "pause_code",
    "last_code",
    "route_version",
    "version",
    "intake",
    "intake_since",
    "last_polled_at",
    "ai_access",
    "agents_send",
}


async def _count(session: AsyncSession) -> tuple[int, int]:
    boxes = await session.scalar(select(func.count()).select_from(Mailbox))
    connectors = await session.scalar(
        select(func.count()).select_from(Connector).where(Connector.purpose == Purpose.MAIL)
    )
    return int(boxes or 0), int(connectors or 0)


async def test_connecting_checks_the_server_first_and_stores_nothing_on_failure(
    people: People, mailing: MailStubs, session: AsyncSession
) -> None:
    refused = await connect_imap(people.alice, mailing, password="wrong", expect=422)
    assert refused["error"]["code"] == "mail.auth_failed"
    assert refused["error"]["details"] == {"part": "imap"}
    refused = await connect_imap(
        people.alice, mailing, imap_host="private.test", imap_port=993, expect=422
    )  # a private address no one listed
    assert refused["error"]["code"] == "mail.blocked"
    refused = await connect_imap(
        people.alice, mailing, smtp_port=mailing.imap["tls"].port, expect=502
    )  # an IMAP server where SMTP should answer
    assert refused["error"]["code"] == "mail.protocol"
    assert await _count(session) == (0, 0)  # nothing stored
    box = await connect_imap(people.alice, mailing, label="Arbeit")
    assert set(box) == SHOWN
    assert (box["kind"], box["address"], box["label"], box["ownership"]) == (
        "imap",
        "anna@example.test",
        "Arbeit",
        "person",
    )
    assert (box["state"], box["route_version"], box["file_sent"]) == ("active", 1, True)
    assert mailing.imap["tls"].state.connections > 0 and mailing.smtp["tls"].state.connections
    assert await _count(session) == (1, 1)
    listed = (await people.alice.get(MAILBOXES)).json()["items"]
    assert [b["id"] for b in listed] == [box["id"]]
    assert (await people.bob.get(MAILBOXES)).json()["items"] == []  # hers alone


async def test_connecting_needs_mail_connect_and_the_switch(
    people: People, mail_egress: MailStubs, secret_key: None
) -> None:
    refused = await connect_imap(people.alice, mail_egress, expect=403)
    assert refused["error"]["code"] == "auth.permission_denied"  # the switch is off
    assert mail_egress.imap["tls"].state.connections == 0  # no server asked
    from tests.factories_integrations import switch_on  # noqa: PLC0415

    await switch_on(people.admin, drive=False, mail=True)
    refused = await connect_imap(people.gast, mail_egress, expect=403)
    assert refused["error"]["code"] == "auth.permission_denied"


async def test_the_password_is_enc_only_and_in_no_answer_log_audit_or_repr(
    people: People,
    mailing: MailStubs,
    session: AsyncSession,
    caplog: pytest.LogCaptureFixture,
) -> None:
    caplog.set_level(logging.DEBUG)
    box = await connect_imap(people.alice, mailing)
    connector = await connector_of(session, box["id"])
    assert connector is not None and connector.auth_kind == AuthKind.PASSWORD
    assert connector.secret_ref is not None and connector.secret_ref.startswith("enc:")
    assert PASSWORD not in connector.secret_ref
    stored = await row(session, box["id"])
    assert stored is not None
    listed = (await people.alice.get(MAILBOXES)).text
    entries = [
        *await audits(session, "mail.connected"),
        *await audits(session, "connector.created"),
    ]
    assert entries
    for text in (listed, str(box), repr(stored), repr(connector), caplog.text):
        assert PASSWORD not in text
    for entry in entries:
        assert PASSWORD not in str(entry.details)
    connected = (await audits(session, "mail.connected"))[-1].details or {}
    assert connected["imap_host"] == "imap.test"
    assert "anna@example.test" not in str(connected)  # never the address


async def test_a_new_host_port_or_security_needs_the_password_again(
    people: People, mailing: MailStubs, session: AsyncSession
) -> None:
    box = await connect_imap(people.alice, mailing)
    starttls = mailing.imap["starttls"].port
    for change in (
        {"imap_host": "other.test"},
        {"imap_port": starttls},
        {"smtp_security": "starttls"},
    ):
        r = await people.alice.patch(of(box["id"]), json={"version": box["version"], **change})
        assert r.status_code == 422, r.text
        assert r.json()["error"]["code"] == "mailbox.secret_required"
    before = await connector_of(session, box["id"])
    r = await people.alice.patch(
        of(box["id"]),
        json={
            "version": box["version"],
            "imap_port": starttls,
            "imap_security": "starttls",
            "password": PASSWORD,
        },
    )
    assert r.status_code == 200, r.text
    changed = r.json()
    assert (changed["imap_port"], changed["imap_security"]) == (starttls, "starttls")
    after = await connector_of(session, box["id"])
    assert before is not None and after is not None and after.id != before.id
    entry = (await audits(session, "mail.changed"))[-1].details or {}
    assert entry["fields"] == ["imap_port", "imap_security", "password"]
    r = await people.alice.patch(  # a label and the sent copy need no password
        of(box["id"]), json={"version": changed["version"], "label": "Neu", "file_sent": False}
    )
    assert r.status_code == 200, r.text
    assert (r.json()["label"], r.json()["file_sent"]) == ("Neu", False)
    assert r.json()["route_version"] == changed["route_version"]


async def test_the_address_cannot_be_changed(people: People, mailing: MailStubs) -> None:
    box = await connect_imap(people.alice, mailing)
    r = await people.alice.patch(
        of(box["id"]), json={"version": box["version"], "address": "other@example.test"}
    )
    assert r.status_code == 422
    assert r.json()["error"]["code"] == "validation_failed"  # the schema's: not a field
    assert (await people.alice.get(MAILBOXES)).json()["items"][0]["address"] == box["address"]


async def test_a_route_change_raises_the_route_version_and_is_refused_while_a_draft_is_sending(
    people: People, mailing: MailStubs
) -> None:
    """Every new route raises `route_version`, nothing else does. The 409
    `mailbox.sending` while a draft is sending (Task 13):
    `test_mail_sending.test_a_route_change_waits_while_a_draft_is_sending`."""
    box = await connect_imap(people.alice, mailing)
    r = await people.alice.patch(
        of(box["id"]), json={"version": box["version"], "password": PASSWORD}
    )
    assert r.status_code == 200, r.text
    assert r.json()["route_version"] == box["route_version"] + 1
    changed = r.json()
    r = await people.alice.patch(
        of(box["id"]), json={"version": changed["version"], "username": "anna@example.test"}
    )
    assert r.status_code == 200, r.text  # the same user name: no new route
    assert r.json()["route_version"] == changed["route_version"]
    r = await people.alice.patch(
        of(box["id"]), json={"version": r.json()["version"], "label": "Postfach"}
    )
    assert r.json()["route_version"] == changed["route_version"]


async def test_reconnecting_keeps_the_row_its_drafts_and_refs(
    people: People, mailing: MailStubs, session: AsyncSession
) -> None:
    """Drafts and refs (tasks 13, 14) hang on the row's id, which stays."""
    box = await connect_imap(people.alice, mailing)
    before = await connector_of(session, box["id"])
    mailing.imap["tls"].state.users["anna@example.test"] = "neues Passwort"
    mailing.smtp["tls"].state.users["anna@example.test"] = "neues Passwort"
    checked = (await people.alice.post(f"{of(box['id'])}/check")).json()
    assert (checked["state"], checked["last_code"]) == ("needs_reconnect", "mail.auth_failed")
    url = f"{of(box['id'])}/reconnect"
    r = await people.alice.post(url, json={"version": checked["version"]})
    assert r.status_code == 422 and r.json()["error"]["code"] == "mailbox.secret_required"
    r = await people.alice.post(
        url, json={"version": checked["version"], "password": "neues Passwort"}
    )
    assert r.status_code == 200, r.text
    again = r.json()["mailbox"]
    assert again["id"] == box["id"]
    assert (again["state"], again["last_code"]) == ("active", None)
    assert again["route_version"] == box["route_version"] + 1
    after = await connector_of(session, box["id"])
    assert before is not None and after is not None and after.id != before.id
    assert await session.get(Connector, before.id) is None  # the old secret is gone


async def test_a_team_mailbox_needs_mail_moderate_and_never_a_personal_space(
    people: People, mailing: MailStubs, make_space: MakeSpace, session: AsyncSession
) -> None:
    team = await make_space(
        SpaceKind.TEAM,
        members=[
            (people.users["alice"], SpaceRole.MODERATOR),
            (people.users["bob"], SpaceRole.EDITOR),
        ],
    )
    refused = await connect_imap(people.bob, mailing, space_id=team.id, expect=403)
    assert refused["error"]["code"] == "auth.permission_denied"
    refused = await connect_imap(people.carol, mailing, space_id=team.id, expect=404)
    assert refused["error"]["code"] == "space.not_found"  # a space she cannot read
    own = await personal_space_of(session, people.users["alice"])
    refused = await connect_imap(people.alice, mailing, space_id=own.id, expect=422)
    assert refused["error"]["code"] == "connector.space_invalid"
    assert mailing.imap["tls"].state.connections == 0  # refused before any server
    box = await connect_imap(people.alice, mailing, space_id=team.id)
    assert (box["ownership"], box["space_id"]) == ("space", str(team.id))
    listed = (await people.bob.get(MAILBOXES)).json()["items"]
    assert [b["id"] for b in listed] == [box["id"]]  # an author reads it
    r = await people.bob.delete(of(box["id"]), params={"version": box["version"]})
    assert r.status_code == 403  # not a moderator
    r = await people.alice.delete(of(box["id"]), params={"version": box["version"]})
    assert r.status_code == 204
    assert await row(session, box["id"]) is None
