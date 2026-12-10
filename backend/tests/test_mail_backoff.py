"""A mailbox left alone for a while (plan M11 task 12, decision 13): three timeouts in a
row hold every call back for a minute, a provider asking to wait is left alone until
then, a refusal of the credentials marks the mailbox, and none of these writes raises
`mailbox.version` (a person's change at the version she read still goes through)."""

import uuid
from datetime import timedelta
from typing import Any

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.clock import SYSTEM_CLOCK
from app.modules.mail import backoff, providers
from app.modules.mail.provider import Listing, NotAuthorized, Throttled
from app.modules.mail.wire.imap_provider import ImapProvider
from tests.factories_dms import People
from tests.factories_inbox import (
    Inboxed,
    _mail_stubs,
    inbox_clock,
    inboxed,
    mail_egress,
    mail_stubs,
    mailing,
    messages,
    mime,
    quick_imap,
    secret_key,
)
from tests.factories_mailboxes import of, row
from tests.support.clock import SettableClock

__all__ = [
    "_mail_stubs",
    "inbox_clock",
    "inboxed",
    "mail_egress",
    "mail_stubs",
    "mailing",
    "quick_imap",
    "secret_key",
]


async def _timed_out(people: People, inboxed: Inboxed) -> None:
    r = await people.alice.get(messages(inboxed.id))
    assert r.status_code == 502, r.text
    assert r.json()["error"]["code"] == "mail.timeout"


async def test_a_backoff_write_never_raises_the_version(
    people: People,
    inboxed: Inboxed,
    quick_imap: ImapProvider,
    inbox_clock: SettableClock,
    session: AsyncSession,
) -> None:
    version = inboxed.box["version"]
    inboxed.imap.state.modes.add("silent")
    await _timed_out(people, inboxed)
    stored = await row(session, inboxed.id)
    assert stored is not None
    assert (stored.version, stored.timeouts, stored.last_code) == (version, 1, "mail.timeout")
    r = await people.alice.patch(of(inboxed.id), json={"version": version, "label": "Neu"})
    assert r.status_code == 200, r.text
    assert r.json()["version"] == version + 1


async def test_three_timeouts_in_a_row_answer_at_once_for_a_minute(
    people: People,
    inboxed: Inboxed,
    quick_imap: ImapProvider,
    inbox_clock: SettableClock,
    session: AsyncSession,
) -> None:
    inboxed.imap.state.modes.add("silent")
    for _ in range(3):
        await _timed_out(people, inboxed)
    reached = inboxed.contacts()
    r = await people.alice.get(messages(inboxed.id))
    assert r.status_code == 503, r.text
    assert (r.json()["error"]["code"], r.headers["retry-after"]) == ("mail.backing_off", "60")
    inbox_clock.advance(timedelta(seconds=45))
    r = await people.alice.get(messages(inboxed.id))
    assert (r.status_code, r.headers["retry-after"]) == (503, "15")
    assert inboxed.contacts() == reached  # nothing was asked meanwhile
    inbox_clock.advance(timedelta(seconds=16))
    inboxed.imap.state.modes.discard("silent")
    inboxed.put(mime("Wieder da", "x"))
    r = await people.alice.get(messages(inboxed.id))
    assert r.status_code == 200, r.text
    stored = await row(session, inboxed.id)
    assert stored is not None
    assert (stored.timeouts, stored.not_before, stored.last_code) == (0, None, None)


async def test_two_timeouts_and_an_answer_start_counting_again(
    people: People,
    inboxed: Inboxed,
    quick_imap: ImapProvider,
    inbox_clock: SettableClock,
) -> None:
    for _ in range(2):
        inboxed.imap.state.modes.add("silent")
        await _timed_out(people, inboxed)
        inboxed.imap.state.modes.discard("silent")
        assert (await people.alice.get(messages(inboxed.id))).status_code == 200
    inboxed.imap.state.modes.add("silent")
    await _timed_out(people, inboxed)
    await _timed_out(people, inboxed)  # still asked: never three in a row


async def test_a_throttled_provider_is_left_alone_until_told(
    people: People,
    inboxed: Inboxed,
    inbox_clock: SettableClock,
    monkeypatch: pytest.MonkeyPatch,
    session: AsyncSession,
) -> None:
    asked: list[str] = []

    class Busy(ImapProvider):
        async def list_inbox(self, access: Any, before: Any, limit: int) -> Listing:
            asked.append("list")
            if len(asked) == 1:
                raise Throttled(120)
            return Listing([], None)

    monkeypatch.setitem(providers.PROVIDERS, "imap", Busy())
    version = inboxed.box["version"]
    r = await people.alice.get(messages(inboxed.id))
    assert r.status_code == 503, r.text
    assert (r.json()["error"]["code"], r.headers["retry-after"]) == ("mail.throttled", "120")
    inbox_clock.advance(timedelta(seconds=100))
    r = await people.alice.get(messages(inboxed.id))
    assert (r.status_code, r.json()["error"]["code"], r.headers["retry-after"]) == (
        503,
        "mail.backing_off",
        "20",
    )
    assert asked == ["list"]
    inbox_clock.advance(timedelta(seconds=20))
    assert (await people.alice.get(messages(inboxed.id))).status_code == 200
    stored = await row(session, inboxed.id)
    assert stored is not None and stored.version == version and stored.not_before is None


async def test_a_provider_failure_is_a_code_and_marks_the_mailbox(
    people: People, inboxed: Inboxed, session: AsyncSession
) -> None:
    version = inboxed.box["version"]
    inboxed.imap.state.users[next(iter(inboxed.imap.state.users))] = "geändert"
    r = await people.alice.get(messages(inboxed.id))
    assert r.status_code == 502, r.text
    body = r.json()["error"]
    assert (body["code"], body["details"]) == ("mail.auth_failed", {"part": "imap"})
    stored = await row(session, inboxed.id)
    assert stored is not None
    assert (stored.state, stored.last_code, stored.version) == (
        "needs_reconnect",
        "mail.auth_failed",
        version,
    )
    reached = inboxed.contacts()
    r = await people.alice.get(messages(inboxed.id))
    assert r.status_code == 409, r.text
    assert r.json()["error"]["details"] == {"state": "needs_reconnect"}
    assert inboxed.contacts() == reached


async def test_a_refusal_after_a_new_route_leaves_the_mailbox_as_it_is(
    session: AsyncSession, people: People, inboxed: Inboxed
) -> None:
    """A call begun with the route before a person's change: its refusal is not the new
    route's."""
    stored = await row(session, inboxed.id)
    assert stored is not None
    await backoff.after_call(
        session,
        uuid.UUID(inboxed.id),
        NotAuthorized(part="imap"),
        SYSTEM_CLOCK.now(),
        route_version=stored.route_version - 1,
    )
    stored = await row(session, inboxed.id)
    assert stored is not None and stored.state == "active"
    assert stored.last_code == "mail.auth_failed"
