"""Review of M10 task 13c (review-task-13c.md): proofs, failing until fixed."""

import asyncio
import uuid
from datetime import timedelta

import pytest
from sqlalchemy import select, text

from app.core import secrets
from app.modules.calendars.models import CalendarSetting
from app.modules.calendars.sync.account_repository import AccountRepository
from app.modules.calendars.sync.accounts import AccountService
from app.modules.calendars.sync.links import LinkService
from app.modules.calendars.sync.local import person
from app.modules.calendars.sync.models import CalendarAccount, CalendarLink, LinkMode, Provider
from app.modules.connectors.models import Purpose
from app.modules.oauth.clients import ClientService
from app.modules.oauth.schemas import ClientUpdate
from app.modules.users.models import User
from app.worker.calendar_sync import CalendarSync
from tests.factories_calendar_sync import account_of, clock, draft, fake, linked, masters
from tests.factories_purposes import calendar_client, calendar_connector
from tests.real_db import RealDb
from tests.support.clock import SettableClock
from tests.support.fake_calendar_provider import FakeCalendarProvider
from tests.support.oauth_stub import OAuthStub

__all__ = ["clock", "fake"]  # fixtures


async def _until(check: object, *, tries: int = 500) -> None:
    for _ in range(tries):
        if check():  # type: ignore[operator]
            return
        await asyncio.sleep(0.01)
    raise AssertionError("never came")


async def test_r13c_1_a_change_during_a_round_leaves_the_account_due_at_once(
    real_db: RealDb, fake: FakeCalendarProvider, clock: SettableClock
) -> None:
    """R13c-1: the person changes a link while a round of her account runs (here its
    mode; linking a second calendar, unlinking, the switch going off and on and a new
    access do the same: each raises the account's version and says "due at once"). The
    round is lost and writes nothing more, its lease included: the account stays
    leased for up to `LEASE` (10 minutes), and neither the next round nor "sync now"
    syncs it, though the answer said it is due at once."""
    at = await linked(real_db, fake, clock)
    fake.add(at.remote, draft("Planung"))
    loop = CalendarSync(real_db.database, providers={"caldav": fake}, clock=clock)
    fake.gate = asyncio.Event()
    first = asyncio.create_task(loop.round())
    try:
        await _until(lambda: fake.in_flight == 1)  # the round reads the provider
        async with real_db.database.session_factory() as session, session.begin():
            actor = await person(session, at.user_id)
            service = LinkService(session, between=session.commit, clock=clock)
            await service.set_mode(actor, at.link_id, LinkMode.READ_ONLY, 1)
    finally:
        fake.gate.set()
        await asyncio.wait_for(first, timeout=10)
    assert await masters(real_db, at.calendar_id) == []  # the lost round wrote nothing
    row = await account_of(real_db, at.account_id)
    assert row.next_sync_at <= clock.now()  # "due at once", as the route answered

    clock.advance(timedelta(seconds=15))  # the loop's next poll
    await loop.round()
    assert fake.calls.count("changes") == 2, "the account waits for its lost round's lease"
    assert [e.title for e in await masters(real_db, at.calendar_id)] == ["Planung"]


async def _waiting_on_a_lock(real_db: RealDb) -> bool:
    async with real_db.database.session_factory() as session:
        found = await session.scalar(
            text(
                "SELECT count(*) FROM pg_stat_activity WHERE datname = current_database()"
                " AND wait_event_type = 'Lock'"
            )
        )
    return bool(found)


async def test_r13c_2_disconnecting_never_deadlocks_with_the_apps_move(
    real_db: RealDb,
    fake: FakeCalendarProvider,
    clock: SettableClock,
    oauth_egress: OAuthStub,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """R13c-2: `AccountService.disconnect` (and `set_access`) lock the account, then
    its connector; a calendar app's move (`connectors/moving.disconnect_client` ->
    `standing.access_lost`) and the end of an OAuth flow (`flow.finish` ->
    `standing.access_restored`) lock the connector, then its accounts. A person who
    disconnects while the administration moves the app meets a deadlock: one of the
    two requests fails with a 500."""
    async with real_db.database.session_factory() as session, session.begin():
        owner = await session.scalar(select(User).where(User.email == real_db.owner_email))
        member = await session.scalar(select(User).where(User.email == real_db.member_email))
        assert owner is not None and member is not None
        session.add(CalendarSetting(org_id=owner.org_id, sync_enabled=True))
        await session.flush()
        google = await calendar_client(session, owner, oauth_egress)
        connector = await calendar_connector(session, member, google)
        connector.secret_ref = secrets.encrypt("access-token")
        account = CalendarAccount(
            org_id=member.org_id,
            user_id=member.id,
            provider=Provider.GOOGLE,
            connector_id=connector.id,
            origins=["https://www.googleapis.com"],
            next_sync_at=clock.now(),
            version=1,
        )
        session.add(account)
        await session.flush()
        account_id, client_id, client_version = account.id, google.id, google.version
        owner_id, member_id = owner.id, member.id

    holds_account, go = asyncio.Event(), asyncio.Event()
    links_of = AccountRepository.links_of

    async def held(self: AccountRepository, account_id: uuid.UUID) -> list[CalendarLink]:
        holds_account.set()  # the account is locked; the connector comes next
        await go.wait()
        return await links_of(self, account_id)

    monkeypatch.setattr(AccountRepository, "links_of", held)

    async def disconnect() -> None:
        async with real_db.database.session_factory() as session, session.begin():
            actor = await person(session, member_id)
            await AccountService(session, clock).disconnect(actor, account_id, keep_events=True)

    async def move() -> None:
        async with real_db.database.session_factory() as session, session.begin():
            actor = await person(session, owner_id)
            change = ClientUpdate(
                token_endpoint=f"{oauth_egress.url}/token2", version=client_version
            )
            await ClientService(session, Purpose.CALENDAR).update(actor, client_id, change)

    person_task = asyncio.create_task(disconnect())
    await asyncio.wait_for(holds_account.wait(), timeout=10)
    admin_task = asyncio.create_task(move())
    for _ in range(500):  # the move holds the connector and waits for the account
        if await _waiting_on_a_lock(real_db):
            break
        await asyncio.sleep(0.01)
    else:
        raise AssertionError("the move never waited")
    go.set()
    outcomes = await asyncio.wait_for(
        asyncio.gather(person_task, admin_task, return_exceptions=True), timeout=30
    )
    failed = [str(o).splitlines()[0][:120] for o in outcomes if isinstance(o, BaseException)]
    assert failed == []  # today: "deadlock detected"
