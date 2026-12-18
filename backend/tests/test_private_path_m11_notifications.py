"""Plan M11 decision 25, task 20: notifications and live events of Drive and mail carry
ids, never content. A mail arriving tells nobody (the intake makes a ticket, reported
by the system, and notifies no one for it); a reply the intake posts into a ticket's
thread tells the ticket's people like a comment, and only those who read the thread;
a mailbox resting (`mail_paused`) and a Drive connection losing its access
(`drive_reconnect`) tell their owner or the space's moderators by label and state.
No notification row, no outbox payload behind one and no activity entry of these
reasons holds a word of the mail or a file; every live event the outbox gives rise to
(published by the worker's own live handlers) carries an event name and ids only."""

import json
import uuid
from collections.abc import Iterator
from datetime import timedelta
from typing import Any

import pytest
from httpx import AsyncClient
from sqlalchemy import inspect, select
from sqlalchemy.ext.asyncio import AsyncSession

import app.worker.handlers  # noqa: F401  (registers every handler)
from app.core.outbox import Event, EventOutbox
from app.modules.drive import notifications as drive_notifications
from app.modules.messaging.live_events import LIVE_NAMES, LiveEvent
from app.modules.messaging.notification_models import Notification
from app.worker.registry import REGISTRY
from tests.factories_dms import People
from tests.factories_drive import REPORT, REPORT_NAME, LinkedFile, linked_file, target_links
from tests.factories_drive_accounts import (
    _drive_stub,
    _oauth_stub,
    drive_app,
    drive_egress,
    drive_google,
    drive_stub,
    oauth_stub,
    public_url,
)
from tests.factories_mail import PRIVATE_MAIL
from tests.factories_mail_loop import Intake, incoming, intake, tickets
from tests.factories_takeover import (
    _mail_stubs,
    mail_egress,
    mail_stubs,
    mailing,
    secret_key,
    take_ticket,
    taking,
)
from tests.factories_tickets import patch
from tests.support.google_drive_stub import DriveStub
from tests.test_drive_takeover import attached
from tests.test_private_path_mail_activity import refuse

__all__ = [
    "_drive_stub",
    "_mail_stubs",
    "_oauth_stub",
    "drive_app",
    "drive_egress",
    "drive_google",
    "drive_stub",
    "intake",
    "linked_file",
    "mail_egress",
    "mail_stubs",
    "mailing",
    "oauth_stub",
    "public_url",
    "secret_key",
    "taking",
]

# The worker's handlers that tell people and publish live (by their stable names).
DELIVERING = frozenset(
    {
        "ticket_timeline",
        "notify_on_ticket",
        "notify_on_message",
        "publish_live",
        "drive_live",
        "mail_live",
        "calendar_live",
        "automation_live",
    }
)
EVERYONE = ("alice", "bob", "carol", "gast", "admin")
MAIL_WORDS = PRIVATE_MAIL.words
FILE_WORDS = (REPORT_NAME, "Quartalsbericht", REPORT, "t-secret", "Eisvogelbrut")


@pytest.fixture
def published(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    """Every live payload a handler builds (what it NOTIFYs)."""
    payloads: list[str] = []
    original = LiveEvent.payload

    def payload(self: LiveEvent) -> str:
        built = original(self)
        payloads.append(built)
        return built

    monkeypatch.setattr(LiveEvent, "payload", payload)
    return payloads


async def deliver(session: AsyncSession) -> None:
    """As the worker would: every outbox event so far, and those its handlers emit, to
    the delivering handlers (a handler runs at least once per event)."""
    seen: set[uuid.UUID] = set()
    while True:
        query = select(EventOutbox).order_by(EventOutbox.id)
        rows = [row for row in await session.scalars(query) if row.id not in seen]
        if not rows:
            return
        for row in rows:
            seen.add(row.id)
            for found in REGISTRY.for_type(row.type):
                if found.name in DELIVERING:
                    await found.func(session, Event.of(row))


def _values(row: Notification) -> str:
    return json.dumps(
        {a.key: getattr(row, a.key) for a in inspect(Notification).mapper.column_attrs},
        default=str,
    )


async def _kept(session: AsyncSession, words: tuple[str, ...]) -> list[Notification]:
    """Every notification so far; none of their columns and none of the outbox payloads
    that announced them holds a word."""
    rows = list(await session.scalars(select(Notification)))
    payloads = json.dumps(list(await session.scalars(select(EventOutbox.payload))))
    for word in words:
        assert word not in payloads, word
        for row in rows:
            assert word not in _values(row), (word, row.reason)
    return rows


async def _activity(client: AsyncClient, reason: str) -> list[dict[str, Any]]:
    r = await client.get("/api/activity", params={"include_done": True})
    assert r.status_code == 200, r.text
    return [e for e in r.json()["items"] if e["reason"] == reason]


async def _reasons(people: People, reason: str) -> dict[str, list[dict[str, Any]]]:
    return {name: await _activity(getattr(people, name), reason) for name in EVERYONE}


def _private_incoming(n: int, **kw: Any) -> bytes:
    sender = f"Geheim <{PRIVATE_MAIL.sender}>"
    return incoming(n, sender=sender, body=f"{PRIVATE_MAIL.text} {n}", **kw)


@pytest.mark.parametrize("reason", ["none_per_mail", "ticket_comment", "mail_paused"])
async def test_no_notification_carries_mail_or_file_content(
    people: People, intake: Intake, session: AsyncSession, reason: str
) -> None:
    subject = PRIVATE_MAIL.subject
    intake.put(_private_incoming(1, subject=subject))
    assert await intake.round(session) == ["ticket"]
    await deliver(session)
    if reason == "none_per_mail":  # a mail arriving tells nobody, a ticket of it neither
        assert await _kept(session, MAIL_WORDS) == []
        assert all(not entries for entries in (await _reasons(people, "assignment")).values())
        return

    if reason == "ticket_comment":  # a reply into the thread tells like a comment
        (made,) = await tickets(session, intake.taking.space.id)
        ticket = (await people.alice.get(f"/api/tickets/{made.number}")).json()
        carol = {"type": "user", "id": people.id("carol")}
        assert (await patch(people.alice, ticket, assignee=carol)).status_code == 200
        reply = _private_incoming(2, subject=f"Re: {subject}", in_reply_to="<in-1@example.test>")
        intake.put(reply)
        intake.clock.advance(timedelta(minutes=10))
        assert await intake.round(session) == ["reply"]
        await deliver(session)
        rows = await _kept(session, MAIL_WORDS)
        told = {(r.user_id, r.reason) for r in rows if r.reason == "ticket_comment"}
        assert told == {(people.users["carol"].id, "ticket_comment")}
        seen = await _reasons(people, "ticket_comment")
        assert [len(seen[name]) for name in EVERYONE] == [0, 0, 1, 0, 0]
        # The snippet is the thread's own text, which she reads there anyway.
        thread = (await people.carol.get(f"/api/tickets/{made.number}/thread")).json()
        r = await people.carol.get(f"/api/conversations/{thread['id']}/messages")
        assert r.status_code == 200 and PRIVATE_MAIL.text in r.text
        return

    await refuse(session, intake.box_id)  # the team mailbox rests: its moderators told
    await deliver(session)
    rows = await _kept(session, MAIL_WORDS)
    assert {r.user_id for r in rows if r.reason == "mail_paused"} == {people.users["alice"].id}
    seen = await _reasons(people, "mail_paused")
    assert [len(seen[name]) for name in EVERYONE] == [1, 0, 0, 0, 0]
    shown = json.dumps(seen)
    for word in (*MAIL_WORDS, intake.taking.box.box["address"]):
        assert word not in shown, word


@pytest.mark.parametrize("reason", ["drive_reconnect", "drive_linked"])
async def test_no_notification_carries_file_content(
    people: People,
    linked_file: LinkedFile,
    drive_google: DriveStub,
    session: AsyncSession,
    reason: str,
) -> None:
    files = linked_file
    if reason == "drive_linked":  # a link on an assigned ticket: a timeline entry only
        carol = {"type": "user", "id": people.id("carol")}
        ticket = (await people.bob.get(f"/api/tickets/{files.ticket['number']}")).json()
        assert (await patch(people.bob, ticket, assignee=carol)).status_code == 200
        await deliver(session)
        before = len(list(await session.scalars(select(Notification))))
        await attached(people, files, drive_google, "t-secret", "text/plain", content=b"x")
        await deliver(session)
        assert len(await _kept(session, FILE_WORDS)) == before  # nobody told of it
        return

    told = await drive_notifications.access_refused(
        session, files.space.org_id, uuid.UUID(files.space_account), "google.not_authorized"
    )
    assert told
    await deliver(session)
    rows = await _kept(session, FILE_WORDS)
    assert {r.user_id for r in rows if r.reason == "drive_reconnect"} == {people.users["bob"].id}
    seen = await _reasons(people, "drive_reconnect")
    assert [len(seen[name]) for name in EVERYONE] == [0, 1, 0, 0, 0]
    shown = json.dumps(seen)
    for word in FILE_WORDS:
        assert word not in shown, word


def _only_ids(payload: str) -> Iterator[str]:
    """What in a live payload is neither the event's name nor an id (nor a step)."""
    for key, value in json.loads(payload).items():
        if key == "t":
            if value not in LIVE_NAMES:
                yield f"t={value}"
        elif key == "k":
            if value is not None and not isinstance(value, int):
                yield f"k={value}"
        elif value is not None:
            try:
                uuid.UUID(str(value))
            except ValueError:
                yield f"{key}={value}"


def _check_live(published: list[str], words: tuple[str, ...]) -> None:
    assert published
    for payload in published:
        assert not list(_only_ids(payload)), payload
        for word in words:
            assert word not in payload


async def test_no_live_event_carries_more_than_ids(
    people: People, intake: Intake, session: AsyncSession, published: list[str]
) -> None:
    """Mail: the intake's ticket and reply, a take-over by hand, an assignment, a draft
    of the team mailbox and the mailbox resting."""
    subject = PRIVATE_MAIL.subject
    intake.put(_private_incoming(1, subject=subject))
    await intake.round(session)
    (made,) = await tickets(session, intake.taking.space.id)
    ticket = (await people.alice.get(f"/api/tickets/{made.number}")).json()
    carol = {"type": "user", "id": people.id("carol")}
    assert (await patch(people.alice, ticket, assignee=carol)).status_code == 200
    intake.put(_private_incoming(2, subject=f"Re: {subject}", in_reply_to="<in-1@example.test>"))
    intake.clock.advance(timedelta(minutes=10))
    await intake.round(session)
    by_hand = intake.put(_private_incoming(3, subject=subject, message_id="<hand@example.test>"))
    await take_ticket(people.bob, intake.taking.box, by_hand, intake.taking.space.id)
    r = await people.bob.post(
        f"/api/mailboxes/{intake.box_id}/drafts",
        json={"subject": subject, "text": PRIVATE_MAIL.text, "to": []},
    )
    assert r.status_code == 201, r.text
    await refuse(session, intake.box_id)
    await deliver(session)
    names = {json.loads(p)["t"] for p in published}
    assert {"ticket.created", "message.created", "notification.created", "mail.changed"} <= names
    _check_live(published, (*MAIL_WORDS, intake.taking.box.box["address"]))


async def test_no_live_event_of_drive_carries_more_than_ids(
    people: People,
    linked_file: LinkedFile,
    drive_google: DriveStub,
    session: AsyncSession,
    published: list[str],
) -> None:
    """Drive: links attached to a ticket and to the space, locked, detached, and a
    connection losing its access."""
    files = linked_file
    link = await attached(people, files, drive_google, "t-secret", "text/plain", content=b"x")
    r = await people.bob.post(
        target_links("space", files.space.id),
        json={"account_id": files.space_account, "file_id": "t-secret"},
    )
    assert r.status_code in (201, 404), r.text
    r = await people.bob.patch(
        f"/api/drive/links/{link['id']}", json={"no_ai": True, "version": link["version"]}
    )
    assert r.status_code == 200, r.text
    r = await people.bob.delete(
        f"/api/drive/links/{link['id']}", params={"version": r.json()["version"]}
    )
    assert r.status_code == 204, r.text
    await drive_notifications.access_refused(
        session, files.space.org_id, uuid.UUID(files.space_account), "google.not_authorized"
    )
    await deliver(session)
    names = {json.loads(p)["t"] for p in published}
    assert {"drive.changed", "ticket.updated", "notification.created"} <= names
    _check_live(published, FILE_WORDS)
