"""The intake's poll loop (plan M11 decision 17, task 15b): rounds bounded by a share of
time, a number of mails and the lease; a mail that fails is tried again and skipped
after three tries; a lost lease or a moderator's change writes nothing; failures back
off and the fifth pauses; the hour's cap holds the cursor; maintenance stops it."""

from datetime import timedelta
from typing import Any

import pytest
from sqlalchemy import select, text, update
from sqlalchemy.exc import DataError, IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.calendars.lease_repository import claim
from app.modules.mail import intake as intake_module
from app.modules.mail import notifications, outcome, poll_work
from app.modules.mail.models import Mailbox
from app.modules.mail.provider import MailFailed, Missing, Throttled
from app.modules.messaging.notification_models import Notification, NotificationReason
from tests.factories_dms import People
from tests.factories_integrations import switch_on
from tests.factories_mail_loop import Hooked, Intake, incoming, intake, mailbox, tickets
from tests.factories_mailboxes import connect_imap, of
from tests.factories_takeover import (
    _mail_stubs,
    mail_egress,
    mail_stubs,
    mailing,
    secret_key,
    taking,
)

__all__ = [
    "_mail_stubs",
    "intake",
    "mail_egress",
    "mail_stubs",
    "mailing",
    "secret_key",
    "taking",
]


async def _titles(session: AsyncSession, intake: Intake) -> list[str]:
    return [t.title for t in await tickets(session, intake.taking.space.id)]


async def test_a_cut_round_and_an_abort_before_the_commit_take_every_mail_once(
    intake: Intake, session: AsyncSession, monkeypatch: pytest.MonkeyPatch
) -> None:
    """`test_every_mail_becomes_exactly_one_ticket` (acceptance b), cut short and
    aborted: the batch is read again and what was taken is passed."""
    monkeypatch.setattr(poll_work, "PER_ROUND", 2)
    for n in (1, 2, 3):
        intake.put(incoming(n))
    assert await intake.round(session) == ["ticket", "ticket"]
    box = await mailbox(session, intake.box_id)
    assert box.poll_cursor is None and box.next_poll_at == intake.clock.now()
    assert await intake.round(session) == ["duplicate", "duplicate", "ticket"]
    intake.put(incoming(4))
    real = outcome.unstuck
    calls: list[str] = []

    def broken(row: Mailbox, remote_id: str) -> None:
        calls.append(remote_id)
        if len(calls) == 1:
            raise RuntimeError("the worker dies before the commit")
        real(row, remote_id)

    monkeypatch.setattr(outcome, "unstuck", broken)
    intake.clock.advance(timedelta(minutes=10))
    assert await intake.round(session) == ["failed"]
    assert await _titles(session, intake) == ["Anfrage 1", "Anfrage 2", "Anfrage 3"]
    intake.clock.advance(timedelta(minutes=10))
    assert await intake.round(session) == ["ticket"]
    assert await _titles(session, intake) == [f"Anfrage {n}" for n in (1, 2, 3, 4)]


async def test_a_flood_stops_at_the_hourly_cap_and_loses_nothing(
    intake: Intake, session: AsyncSession, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(intake_module, "HOURLY", 3)
    told: list[str] = []
    real = notifications.paused

    async def paused(session: AsyncSession, box: Mailbox, code: str) -> int:
        told.append(code)
        return await real(session, box, code)

    monkeypatch.setattr(notifications, "paused", paused)
    for n in range(1, 6):
        intake.put(incoming(n))
    assert await intake.round(session) == ["ticket", "ticket", "ticket", "limited"]
    box = await mailbox(session, intake.box_id)
    assert box.last_code == "mail.intake_limited" and box.poll_cursor is None
    intake.clock.advance(timedelta(minutes=10))
    assert await intake.round(session) == ["duplicate"] * 3 + ["limited"]
    assert told == ["mail.intake_limited"]  # the moderators told once
    notes = await session.scalars(
        select(Notification).where(Notification.reason == NotificationReason.MAIL_PAUSED)
    )
    assert len(list(notes)) == 1
    intake.clock.advance(timedelta(hours=1))
    assert await intake.round(session) == ["duplicate"] * 3 + ["ticket", "ticket"]
    assert len(await _titles(session, intake)) == 5
    assert (await mailbox(session, intake.box_id)).last_code is None


async def test_a_mail_the_database_refuses_is_skipped_and_the_next_is_taken(
    intake: Intake, session: AsyncSession, monkeypatch: pytest.MonkeyPatch
) -> None:
    real = intake_module.create_from_outside

    async def refusing(session: AsyncSession, *args: Any, title: str, **kw: Any) -> Any:
        if title == "Kaputt":
            raise DataError("INSERT", None, Exception("refused"))
        return await real(session, *args, title=title, **kw)

    monkeypatch.setattr(intake_module, "create_from_outside", refusing)
    intake.put(incoming(1, subject="Kaputt"))
    intake.put(incoming(2, subject="Gut"))
    for tries in (1, 2, 3):
        assert await intake.round(session) == []
        box = await mailbox(session, intake.box_id)
        assert box.stuck_tries == tries and box.stuck_remote_id is not None
        assert box.next_poll_at == intake.clock.now()  # tried again at once
    assert await intake.round(session) == ["skipped", "ticket"]
    assert await _titles(session, intake) == ["Gut"]
    box = await mailbox(session, intake.box_id)
    assert (box.stuck_remote_id, box.stuck_tries, box.failures) == (None, 0, 0)


async def test_a_mail_gone_meanwhile_is_skipped_after_three_tries(
    intake: Intake, session: AsyncSession
) -> None:
    gone = intake.put(incoming(1))
    intake.put(incoming(2))

    async def fetching(remote_id: str) -> None:
        if remote_id == gone:
            raise Missing()

    hooked = Hooked(fetch=fetching)
    for _ in range(3):
        assert await intake.round(session, providers=hooked.providers) == []
    assert await intake.round(session, providers=hooked.providers) == ["skipped", "ticket"]
    assert hooked.calls.count(f"fetch {gone}") == 3
    assert (await mailbox(session, intake.box_id)).failures == 0


async def test_a_round_stops_before_its_lease_ends(intake: Intake, session: AsyncSession) -> None:
    for n in (1, 2):
        intake.put(incoming(n))

    async def slow(remote_id: str) -> None:
        intake.clock.advance(timedelta(minutes=8, seconds=1) - timedelta(seconds=1))

    found = await intake.round(session, providers=Hooked(fetch=slow).providers)
    assert found == ["ticket"]
    box = await mailbox(session, intake.box_id)
    assert box.leased_until is None and box.next_poll_at == intake.clock.now()
    assert await intake.round(session) == ["duplicate", "ticket"]


async def test_a_mailbox_gets_at_most_its_share_of_a_round(
    intake: Intake, session: AsyncSession
) -> None:
    for n in (1, 2, 3):
        intake.put(incoming(n))

    async def slow(remote_id: str) -> None:
        intake.clock.advance(timedelta(seconds=31))

    found = await intake.round(session, providers=Hooked(fetch=slow).providers)
    assert found == ["ticket", "ticket"]
    assert await intake.round(session) == ["duplicate", "duplicate", "ticket"]


async def test_a_write_after_a_lost_lease_writes_nothing(
    intake: Intake, session: AsyncSession
) -> None:
    intake.put(incoming(1))

    async def taken_over(remote_id: str) -> None:  # another worker took the row
        await session.execute(
            update(Mailbox)
            .where(Mailbox.id == (await mailbox(session, intake.box_id)).id)
            .values(leased_until=intake.clock.now() + timedelta(hours=1))
        )

    assert await intake.round(session, providers=Hooked(fetch=taken_over).providers) == []
    assert await _titles(session, intake) == []


async def test_a_moderators_change_meanwhile_wins(
    people: People, intake: Intake, session: AsyncSession
) -> None:
    intake.put(incoming(1))

    async def renamed(remote_id: str) -> None:
        box = await mailbox(session, intake.box_id)
        r = await people.alice.patch(
            of(intake.box_id), json={"version": box.version, "label": "Neu"}
        )
        assert r.status_code == 200, r.text

    assert await intake.round(session, providers=Hooked(fetch=renamed).providers) == []
    assert await _titles(session, intake) == []
    box = await mailbox(session, intake.box_id)
    assert box.leased_until is None and box.label == "Neu"
    assert await intake.round(session) == ["ticket"]


async def test_a_resumed_mailbox_takes_what_arrived_while_paused(
    people: People, intake: Intake, session: AsyncSession
) -> None:
    intake.put(incoming(1))
    assert await intake.round(session) == ["ticket"]
    await switch_on(people.admin, drive=None, mail=False)
    intake.put(incoming(2))
    intake.clock.advance(timedelta(minutes=10))
    assert await intake.round(session) == []  # resting: not polled
    await switch_on(people.admin, drive=None, mail=True)
    assert await intake.round(session) == ["ticket"]
    assert await _titles(session, intake) == ["Anfrage 1", "Anfrage 2"]


async def test_a_throttled_mailbox_is_not_polled_before_it_is_told_even_after_a_check(
    people: People, intake: Intake, session: AsyncSession
) -> None:
    async def wait(since: str) -> None:
        raise Throttled(600)

    hooked = Hooked(news=wait)
    assert await intake.round(session, providers=hooked.providers) == ["throttled"]
    box = await mailbox(session, intake.box_id)
    assert box.not_before == intake.clock.now() + timedelta(minutes=10)
    assert box.next_poll_at == box.not_before and box.failures == 0
    r = await people.alice.post(f"{of(intake.box_id)}/check")
    assert r.status_code == 200, r.text
    assert (await mailbox(session, intake.box_id)).next_poll_at == box.not_before
    intake.clock.advance(timedelta(minutes=5))
    calm = Hooked()
    assert await intake.round(session, providers=calm.providers) == []
    assert calm.calls == []
    intake.clock.advance(timedelta(minutes=6))
    await intake.round(session, providers=calm.providers)
    assert calm.calls == ["news"]


async def test_five_failures_pause_and_tell_the_moderators_once(
    people: People, intake: Intake, session: AsyncSession
) -> None:
    async def down(since: str) -> None:
        raise MailFailed("mail.unreachable")

    hooked = Hooked(news=down)
    found: list[str] = []
    waits: list[timedelta] = []
    for _ in range(6):
        found += await intake.round(session, providers=hooked.providers)
        box = await mailbox(session, intake.box_id)
        if box.state == "failing":
            assert box.next_poll_at is not None
            waits.append(box.next_poll_at - intake.clock.now())
        intake.clock.advance(timedelta(minutes=41))
    assert found == ["failed"] * 4 + ["paused"]
    # the backoff grows beyond the 5-minute interval: over an hour before the pause
    assert waits == [timedelta(minutes=m) for m in (5, 10, 20, 40)]
    box = await mailbox(session, intake.box_id)
    assert (box.state, box.pause_code, box.last_code) == ("paused", "failures", "mail.unreachable")
    notes = list(
        await session.scalars(
            select(Notification).where(Notification.reason == NotificationReason.MAIL_PAUSED)
        )
    )
    assert [n.user_id for n in notes] == [people.users["alice"].id]
    r = await people.alice.post(f"{of(intake.box_id)}/check")  # resumes it
    assert r.status_code == 200 and r.json()["state"] == "active"
    box = await mailbox(session, intake.box_id)
    assert box.failures == 0 and box.next_poll_at == intake.clock.now()


async def test_a_failing_mailbox_says_so_and_recovers(
    intake: Intake, session: AsyncSession
) -> None:
    async def down(since: str) -> None:
        raise MailFailed("mail.timeout")

    assert await intake.round(session, providers=Hooked(news=down).providers) == ["failed"]
    box = await mailbox(session, intake.box_id)
    assert (box.state, box.failures) == ("failing", 1)
    assert box.next_poll_at == intake.clock.now() + timedelta(minutes=5)
    intake.clock.advance(timedelta(minutes=6))
    intake.put(incoming(1))
    assert await intake.round(session) == ["ticket"]
    box = await mailbox(session, intake.box_id)
    assert (box.state, box.failures) == ("active", 0)


async def test_intake_pauses_in_maintenance(intake: Intake, session: AsyncSession) -> None:
    intake.put(incoming(1))
    hooked = Hooked()
    assert await intake.round(session, providers=hooked.providers, paused=True) == []
    assert hooked.calls == [] and await _titles(session, intake) == []
    assert (await mailbox(session, intake.box_id)).leased_until is None


async def test_personal_mailboxes_are_never_polled(
    people: People, intake: Intake, session: AsyncSession
) -> None:
    own = await connect_imap(people.bob, intake.taking.box.stubs)
    r = await people.bob.patch(of(own["id"]), json={"version": own["version"], "intake": True})
    assert r.status_code == 422
    with pytest.raises(IntegrityError):
        async with session.begin_nested():
            await session.execute(
                text("UPDATE mailbox SET intake = true, intake_since = now() WHERE id = :id"),
                {"id": own["id"]},
            )
    async with session.begin_nested():
        claimed = await claim(
            session, Mailbox, now=intake.clock.now(), lease=timedelta(minutes=1), limit=10
        )
    assert [str(mid) for mid, _, _ in claimed] == [intake.box_id]
