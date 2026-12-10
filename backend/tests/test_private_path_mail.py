"""Mail read through the inbox routes reaches nobody it is not for (plan M11 task 12,
decision 3, I1, I9): a personal mailbox's mails answer every other caller, an admin
too, like an unknown mailbox, before anything is asked; a team mailbox's go to the
space's authors now (an admin outside the space audited); and no subject, address or
text of a mail goes into a log line, a metric or an error."""

import logging
import uuid

import pytest
from prometheus_client import generate_latest
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.metrics import REGISTRY
from app.core.principal import Principal
from app.modules.audit.models import ADMIN_ACCESS
from app.modules.spaces.models import SpaceKind, SpaceRole
from app.modules.spaces.repository import SpaceRepository
from tests.factories_dms import People
from tests.factories_inbox import (
    Inboxed,
    _mail_stubs,
    attachment,
    inboxed,
    mail_egress,
    mail_stubs,
    mailing,
    message,
    messages,
    mime,
    secret_key,
)
from tests.factories_mail import MailStubs
from tests.factories_mailboxes import audits, connect_imap
from tests.factories_spaces import MakeSpace
from tests.support.imap_stub_box import Mail

__all__ = ["_mail_stubs", "inboxed", "mail_egress", "mail_stubs", "mailing", "secret_key"]

SECRET_SUBJECT = "Kündigung Zeugnis Schmidt"
SECRET_SENDER = "geheim.absender@example.test"
SECRET_TEXT = "Gehaltsangabe 87654 Euro"


def _routes(box_id: str, remote_id: str) -> list[str]:
    return [
        messages(box_id),
        f"{messages(box_id)}/search?q=Gehalt",
        message(box_id, remote_id),
        attachment(box_id, remote_id, 0),
    ]


async def test_nobody_else_reads_a_personal_mailbox(people: People, inboxed: Inboxed) -> None:
    remote_id = inboxed.put(mime(SECRET_SUBJECT, SECRET_TEXT, sender=SECRET_SENDER))
    before = inboxed.contacts()
    for name in ("admin", "bob", "gast"):
        for url in _routes(inboxed.id, remote_id):
            r = await getattr(people, name).get(url)
            assert r.status_code == 404, (name, url, r.text)
            assert r.json()["error"]["code"] == "mailbox.not_found"
    for url in _routes(str(uuid.uuid4()), remote_id):  # an unknown mailbox alike
        r = await people.alice.get(url)
        assert (r.status_code, r.json()["error"]["code"]) == (404, "mailbox.not_found")
    assert inboxed.contacts() == before


async def test_a_team_mailbox_is_read_by_the_spaces_authors_now(
    people: People, mailing: MailStubs, make_space: MakeSpace, session: AsyncSession
) -> None:
    alice, bob = people.users["alice"], people.users["bob"]
    team = await make_space(
        SpaceKind.TEAM, members=[(alice, SpaceRole.MODERATOR), (bob, SpaceRole.EDITOR)]
    )
    box = await connect_imap(people.alice, mailing, space_id=team.id)
    mailing.imap["tls"].state.box.put(Mail(mime(SECRET_SUBJECT, SECRET_TEXT)))
    r = await people.bob.get(messages(box["id"]))
    assert r.status_code == 200, r.text
    assert [m["subject"] for m in r.json()["items"]] == [SECRET_SUBJECT]
    await SpaceRepository(session).set_member(team.id, Principal.user(bob.id), SpaceRole.VIEWER)
    r = await people.bob.get(messages(box["id"]))
    assert (r.status_code, r.json()["error"]["code"]) == (404, "mailbox.not_found")
    r = await people.carol.get(messages(box["id"]))
    assert (r.status_code, r.json()["error"]["code"]) == (404, "mailbox.not_found")
    assert not await audits(session, ADMIN_ACCESS)
    r = await people.admin.get(messages(box["id"]))  # admin power, never a member
    assert r.status_code == 200, r.text
    (audited,) = await audits(session, ADMIN_ACCESS)
    assert (audited.actor_id, audited.target_id) == (people.users["admin"].id, team.id)


async def test_no_subject_or_address_in_logs_metrics_or_errors(
    people: People, inboxed: Inboxed, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.DEBUG)
    remote_id = inboxed.put(mime(SECRET_SUBJECT, SECRET_TEXT, sender=SECRET_SENDER))
    bodies: list[str] = []
    for url in (
        messages(inboxed.id),
        f"{messages(inboxed.id)}/search?q=Gehaltsangabe",
        attachment(inboxed.id, remote_id, 0),  # no attachment: an error
        message(inboxed.id, "7-999"),  # gone: an error
    ):
        r = await people.alice.get(url)
        if r.status_code >= 400:
            bodies.append(r.text)
    r = await people.alice.get(message(inboxed.id, remote_id))
    assert r.json()["subject"] == SECRET_SUBJECT  # shown to her, and only there
    inboxed.imap.state.users[next(iter(inboxed.imap.state.users))] = "anders"
    r = await people.alice.get(message(inboxed.id, remote_id))
    assert r.status_code == 502
    bodies.append(r.text)
    assert len(bodies) == 3
    exposed = generate_latest(REGISTRY).decode()
    assert "herd_mail_provider_calls_total" in exposed and "herd_mail_parse_total" in exposed
    logged = "\n".join(f"{record.getMessage()} {record.__dict__}" for record in caplog.records)
    assert any(record.name == "app.request" for record in caplog.records)
    for secret in (SECRET_SUBJECT, SECRET_SENDER, SECRET_TEXT, "Kündigung", "87654"):
        assert secret not in logged
        assert secret not in exposed
        for body in bodies:
            assert secret not in body
