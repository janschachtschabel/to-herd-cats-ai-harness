"""Drafts (plan M11 decision 15, task 13): kept here, never at the provider; checked as
`compose` writes them; every field change raises the version; a reply quotes the mail
as text and goes to `Reply-To`; a personal mailbox's drafts are its person's alone, a
team mailbox's need `mail.send`; at most 200 open ones; they go with their mailbox and,
ended, 30 days after."""

from datetime import timedelta
from typing import Any

import pytest
from httpx import AsyncClient
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import ValidationFailed
from app.core.principal import Principal
from app.modules.mail.draft_models import MailDraft
from app.modules.mail.draft_texts import checked, outgoing
from app.modules.mail.drafts import MAX_OPEN
from app.modules.spaces.models import SpaceKind, SpaceRole
from app.modules.spaces.repository import SpaceRepository
from app.worker.upkeep import remove_expired
from tests.factories_dms import People
from tests.factories_drafts import (
    BERTA,
    _mail_stubs,
    draft_clock,
    draft_row,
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
)
from tests.factories_inbox import Inboxed
from tests.factories_mail import MailStubs
from tests.factories_mailboxes import connect_imap, of
from tests.factories_spaces import MakeSpace
from tests.support.clock import SettableClock

__all__ = [
    "_mail_stubs",
    "draft_clock",
    "drafting",
    "inboxed",
    "mail_egress",
    "mail_stubs",
    "mailing",
    "secret_key",
]


def _people(n: int, start: int = 0) -> list[dict[str, str]]:
    return [{"name": "", "address": f"p{i}@example.test"} for i in range(start, start + n)]


async def _patch(client: AsyncClient, draft: dict[str, Any], **fields: Any) -> dict[str, Any]:
    r = await client.patch(draft_url(draft["id"]), json={"version": draft["version"], **fields})
    assert r.status_code == 200, r.text
    found: dict[str, Any] = r.json()
    return found


async def test_every_field_change_raises_the_version(people: People, drafting: Inboxed) -> None:
    draft = await make_draft(people.alice, drafting.id)
    assert (draft["state"], draft["version"], draft["reply"]) == ("draft", 1, False)
    seen = draft["version"]
    for change in (
        {"to": [BERTA, {"name": "", "address": "carl@example.test"}]},
        {"cc": [{"name": "Dora", "address": "dora@example.test"}]},
        {"subject": "Neues Angebot"},
        {"text": "Hallo Berta,\n\nanbei."},
    ):
        draft = await _patch(people.alice, draft, **change)
        assert draft["version"] == seen + 1
        seen = draft["version"]
    same = await _patch(people.alice, draft, subject="Neues Angebot")
    assert same["version"] == seen  # nothing changed, nothing raised
    r = await people.alice.patch(draft_url(draft["id"]), json={"version": 1, "text": "x"})
    assert r.status_code == 409
    assert r.json()["error"]["code"] == "mail.draft_version_conflict"
    assert r.json()["error"]["details"] == {"current_version": seen}


async def test_more_than_fifty_recipients_are_refused(people: People, drafting: Inboxed) -> None:
    r = await people.alice.post(drafts_of(drafting.id), json={"to": _people(51)})
    assert r.status_code == 422  # one list beyond 50: the schema
    found = await make_draft(
        people.alice, drafting.id, to=_people(30), cc=_people(21, 30), expect=422
    )
    assert found["error"]["code"] == "mail.recipients_too_many"
    draft = await make_draft(people.alice, drafting.id, to=_people(30), cc=_people(20, 30))
    r = await people.alice.patch(
        draft_url(draft["id"]), json={"version": draft["version"], "cc": _people(21, 30)}
    )
    assert r.json()["error"]["code"] == "mail.recipients_too_many"
    twice = [BERTA, {"name": "B", "address": "BERTA@example.test"}]
    found = await make_draft(people.alice, drafting.id, to=twice, expect=422)
    assert found["error"]["code"] == "mail.recipient_twice"


async def test_a_line_break_in_a_header_is_refused(people: People, drafting: Inboxed) -> None:
    for fields, code in (
        ({"subject": "Angebot\r\nBcc: alle@example.test"}, "mail.header_invalid"),
        ({"to": [{"name": "B\nX", "address": "b@example.test"}]}, "mail.header_invalid"),
        ({"to": [{"name": "", "address": "b@example.test\r\nX"}]}, "mail.header_invalid"),
        ({"to": [{"name": "", "address": "jürgen@example.test"}]}, "mail.address_unsupported"),
        ({"text": "a\0b"}, "validation_failed"),  # no NUL reaches a service from JSON
    ):
        found = await make_draft(people.alice, drafting.id, expect=422, **fields)
        assert found["error"]["code"] == code, fields
    ok = await make_draft(people.alice, drafting.id, to=[{"name": "", "address": "j@bücher.de"}])
    assert ok["to"] == [{"name": "", "address": "j@bücher.de"}]


def test_a_service_refuses_a_nul_in_the_text_too() -> None:
    """A draft made other than from JSON (an agent's, task 19) is checked alike."""
    with pytest.raises(ValidationFailed) as caught:
        checked(outgoing([], [], "", "a\0b", None, ()))
    assert caught.value.code == "mail.text_invalid"


async def test_a_reply_quotes_as_text_keeps_the_thread_and_goes_to_reply_to(
    people: People, drafting: Inboxed, session: AsyncSession
) -> None:
    mail = (
        b"From: Berta Beispiel <berta@example.test>\r\n"
        b"Reply-To: Vertrieb <vertrieb@example.test>\r\n"
        b"To: anna@example.test, carl@example.test\r\nCc: dora@example.test\r\n"
        b"Subject: AW: Re: Angebot\r\nMessage-ID: <m2@example.test>\r\n"
        b"References: <m0@example.test> <m1@example.test>\r\n"
        b"Date: Sun, 1 Mar 2026 10:00:00 +0100\r\n"
        b"Content-Type: text/html; charset=utf-8\r\n\r\n"
        b"<p>Hallo <b>Anna</b>,</p><p># kein Titel</p><script>x()</script>\r\n"
    )
    remote_id = drafting.put(mail)
    r = await people.alice.post(reply_url(drafting.id, remote_id), json={})
    assert r.status_code == 201, r.text
    draft = r.json()
    assert draft["to"] == [{"name": "Vertrieb", "address": "vertrieb@example.test"}]
    assert draft["cc"] == []
    assert (draft["subject"], draft["reply"], draft["state"]) == ("Re: Angebot", True, "draft")
    assert draft["text"].startswith(
        "\n\nAm 01.03.2026 09:00 UTC schrieb Berta Beispiel <berta@example.test>:\n> Hallo"
    )
    assert "<b>" not in draft["text"] and "x()" not in draft["text"]
    assert "> # kein Titel" in draft["text"]
    row = await draft_row(session, draft["id"])
    assert row is not None
    assert row.in_reply_to == "<m2@example.test>"
    assert row.references == ["<m0@example.test>", "<m1@example.test>", "<m2@example.test>"]
    assert row.thread is None  # IMAP knows no thread
    r = await people.alice.post(reply_url(drafting.id, remote_id), json={"all": True})
    everyone = r.json()
    assert [p["address"] for p in everyone["to"]] == [
        "vertrieb@example.test",
        "carl@example.test",
    ]  # never the mailbox's own address
    assert [p["address"] for p in everyone["cc"]] == ["dora@example.test"]


async def test_a_personal_mailboxs_drafts_are_the_owners_alone(
    people: People, drafting: Inboxed
) -> None:
    draft = await make_draft(people.alice, drafting.id)
    body = {"version": draft["version"]}
    for name in ("bob", "admin"):
        client = people.clients[name]
        for r in (
            await client.get(drafts_of(drafting.id)),
            await client.post(drafts_of(drafting.id), json={"to": [BERTA]}),
        ):
            assert r.status_code == 404 and r.json()["error"]["code"] == "mailbox.not_found"
        for r in (
            await client.get(draft_url(draft["id"])),
            await client.patch(draft_url(draft["id"]), json={**body, "text": "x"}),
            await client.post(f"{draft_url(draft['id'])}/send", json=body),
            await client.post(f"{draft_url(draft['id'])}/resend", json=body),
            await client.delete(draft_url(draft["id"]), params=body),
        ):
            assert r.status_code == 404 and r.json()["error"]["code"] == "mail.draft_not_found"
    r = await people.alice.get(draft_url(draft["id"]))
    assert (r.status_code, r.json()["version"]) == (200, 1)
    assert r.headers["cache-control"] == "no-store"


async def test_a_team_draft_needs_mail_send(
    people: People, mailing: MailStubs, session: AsyncSession, make_space: MakeSpace
) -> None:
    alice, bob = people.users["alice"], people.users["bob"]
    team = await make_space(
        SpaceKind.TEAM, members=[(alice, SpaceRole.MODERATOR), (bob, SpaceRole.EDITOR)]
    )
    box = await connect_imap(people.alice, mailing, space_id=team.id)
    draft = await make_draft(people.bob, box["id"])  # an editor writes one
    edited = await _patch(people.alice, draft, text="Von Alice ergänzt")
    assert edited["version"] == 2
    await SpaceRepository(session).set_member(team.id, Principal.user(bob.id), SpaceRole.VIEWER)
    r = await people.bob.get(draft_url(draft["id"]))
    assert r.status_code == 404 and r.json()["error"]["code"] == "mail.draft_not_found"
    r = await people.bob.get(drafts_of(box["id"]))
    assert r.status_code == 404
    r = await people.carol.get(draft_url(draft["id"]))  # never a member
    assert r.status_code == 404


async def test_the_two_hundred_first_open_draft_is_refused(
    people: People, drafting: Inboxed, session: AsyncSession
) -> None:
    first = await make_draft(people.alice, drafting.id)
    row = await draft_row(session, first["id"])
    assert row is not None
    for n in range(MAX_OPEN - 1):
        session.add(
            MailDraft(
                org_id=row.org_id,
                mailbox_id=row.mailbox_id,
                author_type="user",
                author_id=row.author_id,
                to=[],
                cc=[],
                subject="",
                text="",
                references=[],
                message_id=f"<n{n}@example.test>",
                state="failed" if n % 2 else "draft",
            )
        )
    await session.flush()
    found = await make_draft(people.alice, drafting.id, expect=409)
    assert found["error"]["code"] == "mail.draft_limit"
    r = await people.alice.delete(draft_url(first["id"]), params={"version": 1})
    assert r.status_code == 204
    await make_draft(people.alice, drafting.id)  # a discarded one is no longer open


async def test_drafts_go_with_their_mailbox(
    people: People, drafting: Inboxed, session: AsyncSession
) -> None:
    draft = await make_draft(people.alice, drafting.id)
    r = await people.alice.delete(of(drafting.id), params={"version": drafting.box["version"]})
    assert r.status_code == 204, r.text
    assert await draft_row(session, draft["id"]) is None


async def test_the_list_is_paged_newest_first_without_discarded_ones(
    people: People, drafting: Inboxed
) -> None:
    made = [await make_draft(people.alice, drafting.id, subject=f"S{n}") for n in range(3)]
    r = await people.alice.delete(draft_url(made[1]["id"]), params={"version": 1})
    assert r.status_code == 204
    r = await people.alice.delete(draft_url(made[1]["id"]), params={"version": 2})
    assert r.status_code == 409 and r.json()["error"]["details"] == {"state": "discarded"}
    r = await people.alice.get(drafts_of(drafting.id), params={"limit": 1})
    page = r.json()
    assert [d["subject"] for d in page["items"]] == ["S2"]
    r = await people.alice.get(
        drafts_of(drafting.id), params={"limit": 1, "cursor": page["next_cursor"]}
    )
    assert [d["subject"] for d in r.json()["items"]] == ["S0"]
    assert r.json()["next_cursor"] is None


async def test_ended_drafts_are_removed_after_thirty_days(
    people: People, drafting: Inboxed, session: AsyncSession, draft_clock: SettableClock
) -> None:
    kept = await make_draft(people.alice, drafting.id)
    gone = await make_draft(people.alice, drafting.id)
    r = await people.alice.delete(draft_url(gone["id"]), params={"version": 1})
    assert r.status_code == 204
    row = await draft_row(session, gone["id"])
    assert row is not None and row.ended_at == draft_clock.now()
    await remove_expired(session, "mail_draft", draft_clock.now() + timedelta(days=29), 100)
    assert await draft_row(session, gone["id"]) is not None
    await remove_expired(session, "mail_draft", draft_clock.now() + timedelta(days=31), 100)
    assert await draft_row(session, gone["id"]) is None
    assert await draft_row(session, kept["id"]) is not None  # an open one stays
    count = await session.scalar(select(func.count()).select_from(MailDraft))
    assert count == 1


async def test_a_reply_quotes_in_the_language_of_the_person_replying(
    people: People, drafting: Inboxed
) -> None:
    """The quote line follows the replying person's language: an English profile writes
    "On … UTC, … wrote:", never the German line (found while photographing the tour)."""
    mail = (
        b"From: Berta Beispiel <berta@example.test>\r\nSubject: Offer\r\n"
        b"Message-ID: <en1@example.test>\r\nDate: Sun, 1 Mar 2026 10:00:00 +0100\r\n"
        b"Content-Type: text/plain; charset=utf-8\r\n\r\nHello\r\n"
    )
    remote_id = drafting.put(mail)
    me = (await people.alice.get("/api/auth/me")).json()
    r = await people.alice.patch(
        "/api/auth/me", json={"locale": "en", "version": me["user"]["version"]}
    )
    assert r.status_code == 200, r.text
    r = await people.alice.post(reply_url(drafting.id, remote_id), json={})
    assert r.status_code == 201, r.text
    assert r.json()["text"].startswith(
        "\n\nOn 2026-03-01 09:00 UTC, Berta Beispiel <berta@example.test> wrote:\n> Hello"
    )
