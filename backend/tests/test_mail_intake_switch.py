"""Switching a team mailbox's intake (plan M11 decision 17, task 15b): only its space's
moderators, only a space's mailbox; switching on takes nothing from before; a change
or "Prüfen" never brings the next poll before the provider's wait."""

from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.mail import intake_switch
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
from tests.support.clock import SettableClock

__all__ = ["_mail_stubs", "mail_egress", "mail_stubs", "mailing", "secret_key", "taking"]

T0 = datetime(2026, 12, 1, 9, 0, tzinfo=UTC)


async def _version(session: AsyncSession, taking: Taking) -> int:
    stored = await row(session, taking.box.id)
    assert stored is not None
    return stored.version


@pytest.fixture
def switch_clock(monkeypatch: pytest.MonkeyPatch) -> SettableClock:
    clock = SettableClock(T0)
    monkeypatch.setattr(intake_switch, "CLOCK", clock)
    return clock


async def test_a_moderator_switches_the_intake_on_from_now(
    people: People, taking: Taking, session: AsyncSession, switch_clock: SettableClock
) -> None:
    listed = (await people.alice.get("/api/mailboxes")).json()["items"]
    box = next(found for found in listed if found["id"] == taking.box.id)
    assert box["intake"] is False and box["intake_since"] is None
    r = await people.alice.patch(
        of(taking.box.id), json={"version": box["version"], "intake": True}
    )
    assert r.status_code == 200, r.text
    shown = r.json()
    assert shown["intake"] is True and shown["version"] == box["version"] + 1
    assert datetime.fromisoformat(shown["intake_since"]) == T0
    stored = await row(session, taking.box.id)
    assert stored is not None and stored.next_poll_at == T0 and stored.poll_cursor is None
    changed = await audits(session, "mail.changed")
    assert changed[-1].details == {"fields": ["intake"]}
    again = await people.alice.patch(
        of(taking.box.id), json={"version": shown["version"], "intake": True}
    )
    assert again.json()["version"] == shown["version"]  # nothing changed


async def test_only_its_moderators_switch_it(
    people: People, taking: Taking, session: AsyncSession
) -> None:
    version = await _version(session, taking)
    r = await people.bob.patch(of(taking.box.id), json={"version": version, "intake": True})
    assert r.status_code == 403, r.text
    r = await people.carol.patch(of(taking.box.id), json={"version": version, "intake": True})
    assert r.status_code in (403, 404), r.text  # a viewer reads no mail of the space


async def test_a_personal_mailbox_has_no_intake(people: People, taking: Taking) -> None:
    own = await connect_imap(people.bob, taking.box.stubs)
    r = await people.bob.patch(of(own["id"]), json={"version": own["version"], "intake": True})
    assert r.status_code == 422 and r.json()["error"]["code"] == "mailbox.intake_team_only"


async def test_neither_a_change_nor_a_check_brings_the_poll_before_the_wait(
    people: People, taking: Taking, session: AsyncSession, switch_clock: SettableClock
) -> None:
    stored = await row(session, taking.box.id)
    assert stored is not None
    stored.not_before = T0 + timedelta(minutes=30)
    await session.flush()
    version = await _version(session, taking)
    r = await people.alice.patch(of(taking.box.id), json={"version": version, "intake": True})
    assert r.status_code == 200, r.text
    stored = await row(session, taking.box.id)
    assert stored is not None and stored.next_poll_at == T0 + timedelta(minutes=30)
    stored.failures = 3
    await session.flush()
    r = await people.alice.post(f"{of(taking.box.id)}/check")
    assert r.status_code == 200, r.text
    stored = await row(session, taking.box.id)
    assert stored is not None and stored.failures == 0
    assert stored.next_poll_at == T0 + timedelta(minutes=30)


async def test_switching_off_stops_the_polls(
    people: People, taking: Taking, session: AsyncSession, switch_clock: SettableClock
) -> None:
    version = await _version(session, taking)
    on = (
        await people.alice.patch(of(taking.box.id), json={"version": version, "intake": True})
    ).json()
    off = await people.alice.patch(
        of(taking.box.id), json={"version": on["version"], "intake": False}
    )
    assert off.status_code == 200 and off.json()["intake"] is False
    stored = await row(session, taking.box.id)
    assert stored is not None and stored.next_poll_at is None
