"""The intake's poll loop on the committed database (plan M11 decision 17, task 15b, I5):
no transaction while a server answers, one worker at a time per mailbox, a lost worker
taken over after its lease, the intake and a manual takeover of one mail make one
ticket, a hanging mail host holds back no reminder, and the worker serves the loop."""

import asyncio
import uuid
from datetime import datetime, timedelta

import pytest
from sqlalchemy import func, select

from app.modules.mail import intake_switch
from app.modules.mail.models import Mailbox
from app.modules.mail.providers import PROVIDERS
from app.modules.tickets.models import WorkItem
from app.worker.calendar_due import CalendarDue
from app.worker.dispatcher import Dispatcher
from app.worker.mail_poll import MailPoll
from app.worker.main import Worker, create_worker
from app.worker.registry import HandlerRegistry
from tests.factories_connectors import secret_key
from tests.factories_mail import MailStubs, _mail_stubs, mail_egress, mail_stubs
from tests.factories_mail_loop import ARRIVED, T0, Hooked, Ready, incoming, ready
from tests.factories_takeover import taken_url
from tests.real_db import MakeRealClient, RealDb
from tests.support.clock import SettableClock
from tests.support.imap_stub_box import Mail
from tests.test_calendar_due_loop import DUE, _events

__all__ = ["_mail_stubs", "mail_egress", "mail_stubs", "secret_key"]


@pytest.fixture
async def at(
    real_db: RealDb, make_real_client: MakeRealClient, mail_egress: MailStubs, secret_key: None
) -> Ready:
    return await ready(real_db, make_real_client, mail_egress, SettableClock(T0))


def _put(stubs: MailStubs, raw: bytes, when: datetime = ARRIVED) -> str:
    box = stubs.imap["tls"].state.box
    return f"{box.validity}-{box.put(Mail(raw, when))}"


def _loop(real_db: RealDb, clock: SettableClock, hooked: Hooked | None = None) -> MailPoll:
    return MailPoll(
        real_db.database,
        clock=clock,
        paused=lambda: False,
        providers=hooked.providers if hooked is not None else PROVIDERS,
    )


async def _tickets(real_db: RealDb, at: Ready) -> int:
    async with real_db.database.session_factory() as session:
        found = await session.scalar(
            select(func.count())
            .select_from(WorkItem)
            .where(WorkItem.space_id == uuid.UUID(at.space_id))
        )
    return int(found or 0)


async def _box(real_db: RealDb, at: Ready) -> Mailbox:
    async with real_db.database.session_factory() as session:
        found = await session.get(Mailbox, uuid.UUID(at.mailbox_id))
    assert found is not None
    return found


async def _until(hooked: Hooked, call: str) -> None:
    for _ in range(500):
        if call in hooked.calls:
            return
        await asyncio.sleep(0.02)
    raise AssertionError(f"never called: {call}")


async def test_no_transaction_is_open_during_a_provider_call(
    real_db: RealDb, at: Ready, mail_egress: MailStubs
) -> None:
    _put(mail_egress, incoming(1))
    pool = real_db.database.engine.pool
    held: list[int] = []

    async def note(_: str) -> None:
        held.append(pool.checkedout())  # type: ignore[attr-defined]

    hooked = Hooked(news=note, fetch=note)
    await _loop(real_db, SettableClock(ARRIVED), hooked).round()
    assert hooked.calls[:2] == ["news", f"fetch {hooked.calls[1].split(' ')[1]}"]
    assert held and set(held) == {0}
    assert await _tickets(real_db, at) == 1


async def test_two_workers_never_poll_one_mailbox_at_once(
    real_db: RealDb, at: Ready, mail_egress: MailStubs
) -> None:
    _put(mail_egress, incoming(1))
    gate = asyncio.Event()

    async def wait(_: str) -> None:
        await gate.wait()

    first = Hooked(news=wait)
    clock = SettableClock(ARRIVED)
    running = asyncio.create_task(_loop(real_db, clock, first).round())
    try:
        await _until(first, "news")
        second = Hooked()
        assert await _loop(real_db, clock, second).round() is False
        assert second.calls == []  # leased by the first
    finally:
        gate.set()
        await asyncio.wait_for(running, timeout=30)
    assert await _tickets(real_db, at) == 1


async def test_a_lost_worker_is_taken_over_after_the_lease(
    real_db: RealDb, at: Ready, mail_egress: MailStubs
) -> None:
    _put(mail_egress, incoming(1))
    hang = asyncio.Event()

    async def wait(_: str) -> None:
        await hang.wait()

    lost = Hooked(news=wait)
    clock = SettableClock(ARRIVED)
    running = asyncio.create_task(_loop(real_db, clock, lost).round())
    await _until(lost, "news")
    running.cancel()  # the worker is gone; its lease stays
    with pytest.raises(asyncio.CancelledError):
        await running
    assert (await _box(real_db, at)).leased_until is not None
    assert await _loop(real_db, clock, Hooked()).round() is False
    assert await _tickets(real_db, at) == 0
    clock.advance(timedelta(minutes=11))
    assert await _loop(real_db, clock).round() is False
    assert await _tickets(real_db, at) == 1


async def test_intake_and_a_manual_takeover_of_one_mail_make_one_ticket(
    real_db: RealDb, at: Ready, mail_egress: MailStubs
) -> None:
    first = _put(mail_egress, incoming(1))

    async def take(remote_id: str) -> None:  # a moderator takes it while the intake reads
        url = taken_url(at.mailbox_id, remote_id, "ticket")
        r = await at.client.post(url, json={"space_id": at.space_id})
        assert r.status_code == 201, r.text

    await _loop(real_db, SettableClock(ARRIVED), Hooked(fetch=take)).round()
    assert await _tickets(real_db, at) == 1

    second = _put(mail_egress, incoming(2))  # the intake first, then by hand
    clock = SettableClock(ARRIVED + timedelta(hours=1))
    await _loop(real_db, clock).round()
    assert await _tickets(real_db, at) == 2
    r = await at.client.post(
        taken_url(at.mailbox_id, second, "ticket"), json={"space_id": at.space_id}
    )
    assert r.status_code == 409 and r.json()["error"]["code"] == "mail.already_taken"
    assert first != second


async def test_a_hanging_mail_host_delays_no_reminder(
    real_db: RealDb,
    make_real_client: MakeRealClient,
    mail_egress: MailStubs,
    secret_key: None,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    await _events(real_db, 1, monkeypatch)
    clock = SettableClock(DUE)
    await ready(real_db, make_real_client, mail_egress, clock)
    hang = asyncio.Event()

    async def wait(_: str) -> None:
        await hang.wait()

    hooked = Hooked(news=wait)
    polling = asyncio.create_task(_loop(real_db, clock, hooked).round())
    try:
        await _until(hooked, "news")
        fired = await CalendarDue(real_db.database, clock=clock, paused=lambda: False).fire_one()
        assert fired is not None and fired.outcome == "sent"
        assert not polling.done()  # still waiting on its host
    finally:
        hang.set()
        await asyncio.wait_for(polling, timeout=30)


async def test_the_worker_serves_the_mail_loop(
    real_db: RealDb, at: Ready, mail_egress: MailStubs
) -> None:
    assert isinstance(create_worker(real_db.database).mailing, MailPoll)
    _put(mail_egress, incoming(1))
    worker = Worker(
        Dispatcher(real_db.database, HandlerRegistry()),
        mailing=_loop(real_db, SettableClock(ARRIVED)),
    )
    task = asyncio.create_task(worker.serve())
    try:
        for _ in range(200):
            if await _tickets(real_db, at):
                break
            await asyncio.sleep(0.05)
    finally:
        worker.should_exit = True
        await asyncio.wait_for(task, timeout=10)
    assert await _tickets(real_db, at) == 1
    assert intake_switch.TEAM_ONLY == "mailbox.intake_team_only"
