"""The states of a send (review M11 task 13, R13-1..R13-4): `sending` only while a send
runs, `unknown` when it may have gone; resent only from `unknown` or `failed` (or a
`sending` one no send can still run for, `SEND_STALE`); never discarded while it runs;
each attempt counts toward the day; a stale version answers 409; a reply-all beyond 50
people is refused, never cut."""

import uuid

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.mail import gate, sending
from app.modules.mail.attempt_repository import AttemptRepository
from app.modules.mail.draft_models import SEND_STALE
from app.modules.mail.gmail import provider as gmail_provider
from app.modules.mail.wire import connection
from tests.factories_calendar import actor_of
from tests.factories_dms import People
from tests.factories_drafts import (
    _mail_stubs,
    draft_clock,
    draft_row,
    draft_url,
    drafting,
    inboxed,
    mail_egress,
    mail_stubs,
    mailing,
    make_draft,
    reply_url,
    secret_key,
    send,
    sent_messages,
)
from tests.factories_inbox import Inboxed
from tests.factories_mailboxes import audits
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


def test_a_send_never_outlives_send_stale() -> None:
    """The gate's wait, the send's call and the sent copy's call fit well within it."""
    longest = gate.WAIT_SECONDS + 2 * max(connection.CALL_SECONDS, gmail_provider.CALL_SECONDS)
    assert SEND_STALE.total_seconds() >= longest + 30


async def _running(
    people: People, drafting: Inboxed, session: AsyncSession
) -> dict[str, object]:
    """A draft whose send began (committed `sending` in the test's session) and whose
    provider was not asked yet."""
    draft = await make_draft(people.alice, drafting.id)
    actor = await actor_of(session, people.users["alice"])
    await sending.begin(session, actor.org_id, uuid.UUID(draft["id"]), 1, by=actor)
    r = await people.alice.get(draft_url(draft["id"]))
    assert (r.json()["state"], r.json()["version"]) == ("sending", 2)
    return r.json()


async def test_a_running_send_is_neither_resent_nor_discarded(
    people: People, drafting: Inboxed, session: AsyncSession, draft_clock: SettableClock
) -> None:
    running = await _running(people, drafting, session)
    found = await send(people.alice, running, again=True, expect=409)
    assert (found["error"]["code"], found["error"]["details"]) == (
        "mail.draft_state",
        {"state": "sending"},
    )
    r = await people.alice.delete(draft_url(running["id"]), params={"version": 2})
    assert r.status_code == 409 and r.json()["error"]["code"] == "mail.draft_sending"
    assert sent_messages(drafting) == []
    draft_clock.advance(SEND_STALE)  # its worker was lost: it counts as unknown
    r = await people.alice.get(draft_url(running["id"]))
    assert r.json()["state"] == "unknown"
    assert (await send(people.alice, r.json(), again=True))["state"] == "sent"
    assert len(sent_messages(drafting)) == 1


async def test_a_stale_call_writes_nothing_when_it_ends(
    people: People, drafting: Inboxed, session: AsyncSession, draft_clock: SettableClock
) -> None:
    draft = await make_draft(people.alice, drafting.id)
    actor = await actor_of(session, people.users["alice"])
    sendable = await sending.begin(session, actor.org_id, uuid.UUID(draft["id"]), 1, by=actor)
    draft_clock.advance(SEND_STALE)
    outcome = await sending.transmit(sendable)
    await sending.finish(session, actor.org_id, sendable, outcome, by=actor)
    row = await draft_row(session, draft["id"])
    assert row is not None and (row.state, row.version) == ("sending", 2)  # read as unknown
    assert await audits(session, "mail.sent") == []


async def test_an_unknown_draft_may_be_discarded_and_is_audited_so(
    people: People, drafting: Inboxed, session: AsyncSession
) -> None:
    drafting.stubs.smtp["tls"].state.modes.add("drop_after_data")
    unknown = await send(people.alice, await make_draft(people.alice, drafting.id))
    assert unknown["state"] == "unknown"
    r = await people.alice.delete(
        draft_url(unknown["id"]), params={"version": unknown["version"]}
    )
    assert r.status_code == 204
    [entry] = await audits(session, "mail.unknown_discarded")
    assert entry.details == {"mailbox_id": drafting.id, "state": "unknown"}  # ids only
    draft = await make_draft(people.alice, drafting.id)
    r = await people.alice.delete(draft_url(draft["id"]), params={"version": 1})
    assert r.status_code == 204
    assert len(await audits(session, "mail.unknown_discarded")) == 1  # a plain one is not


async def test_discarding_with_a_stale_version_answers_409(
    people: People, drafting: Inboxed
) -> None:
    draft = await make_draft(people.alice, drafting.id)
    r = await people.alice.patch(draft_url(draft["id"]), json={"version": 1, "text": "Neu"})
    assert r.json()["version"] == 2
    r = await people.alice.delete(draft_url(draft["id"]), params={"version": 1})
    assert r.status_code == 409
    assert r.json()["error"] == {
        **r.json()["error"],
        "code": "mail.draft_version_conflict",
        "details": {"current_version": 2},
    }
    r = await people.alice.get(draft_url(draft["id"]))
    assert r.json()["state"] == "draft"


async def test_every_send_begun_is_an_attempt(
    people: People, drafting: Inboxed, session: AsyncSession, draft_clock: SettableClock
) -> None:
    drafting.stubs.smtp["tls"].state.modes.add("drop_after_data")
    unknown = await send(people.alice, await make_draft(people.alice, drafting.id))
    await send(people.alice, unknown, again=True)
    drafting.stubs.smtp["tls"].state.modes.clear()
    await send(people.alice, await make_draft(people.alice, drafting.id))
    actor = await actor_of(session, people.users["alice"])
    attempts = AttemptRepository(session, actor.org_id)
    count, oldest = await attempts.since(uuid.UUID(drafting.id), draft_clock.now())
    assert (count, oldest) == (3, draft_clock.now())


@pytest.mark.parametrize("field", ["To", "Reply-To"])
async def test_a_reply_beyond_fifty_people_is_refused_never_cut(
    people: People, drafting: Inboxed, field: str
) -> None:
    many = ", ".join(f"p{i}@example.test" for i in range(51))
    mail = (
        f"From: Berta <berta@example.test>\r\n{field}: {many}\r\n"
        "Subject: Rundmail\r\nMessage-ID: <r@example.test>\r\n\r\nHallo\r\n"
    ).encode()
    remote_id = drafting.put(mail)
    r = await people.alice.post(reply_url(drafting.id, remote_id), json={"all": True})
    assert r.status_code == 422 and r.json()["error"]["code"] == "mail.recipients_too_many"
    r = await people.alice.get(f"/api/mailboxes/{drafting.id}/drafts")
    assert r.json()["items"] == []
