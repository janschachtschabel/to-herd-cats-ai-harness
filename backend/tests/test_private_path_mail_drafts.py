"""Drafts and sending reach nobody they are not for (plan M11 task 13, decisions 3 and
15, I1, I7, I9): a personal mailbox's drafts answer every other caller, an admin too,
like an unknown draft; a team mailbox's go to the space's authors now (an admin outside
the space audited); and no subject, address or text of a draft or of the mail it answers
goes into a log line, a metric, the audit, an outbox event or an error."""

import json
import logging
import uuid

import pytest
from prometheus_client import generate_latest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.metrics import REGISTRY
from app.core.outbox import EventOutbox
from app.core.principal import Principal
from app.modules.audit.models import ADMIN_ACCESS, AuditLog
from app.modules.spaces.models import SpaceKind, SpaceRole
from app.modules.spaces.repository import SpaceRepository
from tests.factories_dms import People
from tests.factories_drafts import (
    _mail_stubs,
    draft_url,
    drafting,
    drafts_of,
    inboxed,
    mail_egress,
    mail_stubs,
    mailing,
    make_draft,
    reply_url,
    secret_key,
    send,
)
from tests.factories_inbox import Inboxed
from tests.factories_mail import MailStubs, PrivateMail, private_mail
from tests.factories_mailboxes import audits, connect_imap
from tests.factories_spaces import MakeSpace

__all__ = [
    "_mail_stubs",
    "drafting",
    "inboxed",
    "mail_egress",
    "mail_stubs",
    "mailing",
    "private_mail",
    "secret_key",
]

SECRET_TO = {"name": "Vertraulich Empfängerin", "address": "vertraulich@example.test"}


def _draft_routes(draft_id: object) -> list[tuple[str, str, dict[str, object] | None]]:
    url = draft_url(draft_id)
    return [
        ("GET", url, None),
        ("PATCH", url, {"version": 1, "subject": "x"}),
        ("DELETE", f"{url}?version=1", None),
        ("POST", f"{url}/send", {"version": 1}),
        ("POST", f"{url}/resend", {"version": 1}),
    ]


async def test_nobody_else_reaches_a_personal_mailboxs_drafts(
    people: People, drafting: Inboxed, private_mail: PrivateMail
) -> None:
    remote_id = private_mail.put(drafting.imap.state.box)
    draft = await make_draft(people.alice, drafting.id, to=[SECRET_TO])
    before = drafting.contacts()
    for name in ("admin", "bob", "gast"):
        client = getattr(people, name)
        for method, url, body in _draft_routes(draft["id"]):
            r = await client.request(method, url, json=body)
            assert (r.status_code, r.json()["error"]["code"]) == (404, "mail.draft_not_found"), (
                name,
                method,
                url,
            )
        for method, url in (
            ("GET", drafts_of(drafting.id)),
            ("POST", drafts_of(drafting.id)),
            ("POST", reply_url(drafting.id, remote_id)),
        ):
            r = await client.request(method, url, json={} if method == "POST" else None)
            assert (r.status_code, r.json()["error"]["code"]) == (404, "mailbox.not_found")
    for method, url, body in _draft_routes(uuid.uuid4()):  # an unknown draft alike
        r = await people.alice.request(method, url, json=body)
        assert (r.status_code, r.json()["error"]["code"]) == (404, "mail.draft_not_found")
    assert drafting.contacts() == before
    assert drafting.stubs.smtp["tls"].state.messages == []


async def test_a_team_mailboxs_drafts_go_to_the_spaces_authors_now(
    people: People,
    mailing: MailStubs,
    make_space: MakeSpace,
    session: AsyncSession,
) -> None:
    alice, bob = people.users["alice"], people.users["bob"]
    team = await make_space(
        SpaceKind.TEAM, members=[(alice, SpaceRole.MODERATOR), (bob, SpaceRole.EDITOR)]
    )
    box = await connect_imap(people.alice, mailing, space_id=team.id)
    draft = await make_draft(people.bob, box["id"], to=[SECRET_TO])
    r = await people.alice.get(draft_url(draft["id"]))
    assert r.status_code == 200, r.text  # the space's draft, not only its author's
    await SpaceRepository(session).set_member(team.id, Principal.user(bob.id), SpaceRole.VIEWER)
    for client in (people.bob, people.carol):
        r = await client.get(draft_url(draft["id"]))
        assert (r.status_code, r.json()["error"]["code"]) == (404, "mail.draft_not_found")
        r = await client.get(drafts_of(box["id"]))
        assert (r.status_code, r.json()["error"]["code"]) == (404, "mailbox.not_found")
    assert not await audits(session, ADMIN_ACCESS)
    r = await people.admin.get(draft_url(draft["id"]))  # admin power, never a member
    assert r.status_code == 200, r.text
    (audited,) = await audits(session, ADMIN_ACCESS)
    assert (audited.actor_id, audited.target_id) == (people.users["admin"].id, team.id)


async def test_no_draft_content_in_logs_metrics_audit_events_or_errors(
    people: People,
    drafting: Inboxed,
    session: AsyncSession,
    caplog: pytest.LogCaptureFixture,
    private_mail: PrivateMail,
) -> None:
    caplog.set_level(logging.DEBUG)
    remote_id = private_mail.put(drafting.imap.state.box)
    r = await people.alice.post(reply_url(drafting.id, remote_id), json={"all": True})
    assert r.status_code == 201, r.text
    draft = r.json()
    assert draft["subject"] == f"Re: {private_mail.subject}"  # shown to her, and only there
    bodies: list[str] = []
    r = await people.alice.patch(
        draft_url(draft["id"]), json={"version": draft["version"] + 5, "subject": "x"}
    )
    assert r.status_code == 409
    bodies.append(r.text)
    twice = {"version": draft["version"], "to": [SECRET_TO, SECRET_TO]}
    r = await people.alice.patch(draft_url(draft["id"]), json=twice)
    assert r.status_code == 422
    bodies.append(r.text)
    r = await people.alice.patch(
        draft_url(draft["id"]),
        json={"version": draft["version"], "cc": [SECRET_TO], "text": private_mail.text},
    )
    assert r.status_code == 200, r.text
    drafting.stubs.smtp["tls"].state.refuse.add(SECRET_TO["address"])
    failed = await send(people.alice, r.json())
    assert (failed["state"], failed["last_code"]) == ("failed", "mail.recipient_refused")
    drafting.stubs.smtp["tls"].state.refuse.clear()
    sent = await send(people.alice, failed)  # a failed draft is sent as it is
    assert sent["state"] == "sent", sent
    assert len(drafting.stubs.smtp["tls"].state.messages) == 1
    exposed = generate_latest(REGISTRY).decode()
    assert "herd_mail_sends_total" in exposed
    logged = "\n".join(
        f"{record.getMessage()} {record.__dict__}"
        for record in caplog.records
        if not record.name.startswith("tests.")  # the stubs' own lines
    )
    assert any(record.name == "app.request" for record in caplog.records)
    audited = [
        json.dumps(entry.details or {}, ensure_ascii=False)
        for entry in await session.scalars(select(AuditLog))
    ]
    assert any('"recipients"' in entry for entry in audited)  # `mail.sent`: a count
    events = [
        json.dumps(event.payload, ensure_ascii=False)
        for event in await session.scalars(select(EventOutbox))
    ]
    words = (*private_mail.words, SECRET_TO["address"], SECRET_TO["name"], "Vertraulich")
    for secret in words:
        assert secret not in logged, secret
        assert secret not in exposed, secret
        for found in (*bodies, *audited, *events):
            assert secret not in found, secret
