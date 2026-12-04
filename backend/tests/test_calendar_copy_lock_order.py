"""A copy's event link belongs to another person's account than its event's calendar
(re-check RC16-2): an outright deletion takes the copies' event links before it locks
or deletes the event rows, as a push, a mark and a read-back take an event link before
its event, so a deletion and another person's round never wait in a circle."""

import asyncio
from datetime import timedelta

import pytest
from sqlalchemy import text
from sqlalchemy.exc import OperationalError

from app.modules.calendars.sync import copies, pull_item
from app.modules.calendars.sync.models import CalendarEventLink
from app.modules.calendars.sync.remote_ids import copy_id
from tests.factories_calendar_sync import change, clock, event_links
from tests.factories_copies import (
    SINGLE,
    google_for,
    invite,
    make_event,
    masters_in,
    synced,
    user_id,
)
from tests.factories_google import _google_stub, _oauth_stub, google_egress, google_stub, oauth_stub
from tests.real_db import RealDb
from tests.support.clock import SettableClock
from tests.support.google_calendar_stub import GoogleStub
from tests.support.oauth_stub import OAuthStub

__all__ = ["_google_stub", "_oauth_stub", "clock", "google_egress", "google_stub", "oauth_stub"]


async def _waiting_on_a_lock(real_db: RealDb) -> bool:
    async with real_db.database.session_factory() as session:
        found = await session.scalar(
            text(
                "SELECT count(*) FROM pg_stat_activity WHERE datname = current_database()"
                " AND wait_event_type = 'Lock'"
            )
        )
    return bool(found)


async def test_a_deletion_there_and_the_invitees_push_never_deadlock(
    real_db: RealDb,
    google_egress: GoogleStub,
    oauth_stub: OAuthStub,
    clock: SettableClock,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Olga's round deletes her event outright (deleted at her Google) while Anna's
    round holds the event's copy link and is about to read the event."""
    olga_id = await user_id(real_db, real_db.owner_email)
    anna = await user_id(real_db, real_db.member_email)
    olga = await google_for(
        real_db, google_egress, oauth_stub, clock, olga_id, "olga@x.com", target=False
    )
    at = await google_for(real_db, google_egress, oauth_stub, clock, anna, "anna@x.com")
    event_id = await make_event(real_db, olga.calendar_id, olga_id, "Runde", SINGLE)
    await invite(real_db, event_id, [anna])
    await synced(real_db, google_egress, olga, clock)
    await synced(real_db, google_egress, at, clock)
    rid = copy_id(at.account_id, event_id, 0)
    assert rid in masters_in(google_egress, at.remote)
    await change(real_db, event_id, title="Neu")  # Anna's copy marked: her push reads it
    await synced(real_db, google_egress, olga, clock)
    google_egress.state.remove(
        olga.remote, CalendarEventLink.remote_id_for(event_id, 0)
    )  # deleted at Olga's Google

    holds_link, go = asyncio.Event(), asyncio.Event()
    copy_rows = copies.copy_rows

    async def held(*args: object, **kwargs: object) -> object:
        holds_link.set()  # the copy's event link is locked; the event next
        await go.wait()
        return await copy_rows(*args, **kwargs)  # type: ignore[arg-type]

    monkeypatch.setattr(copies, "copy_rows", held)
    anna_round = asyncio.create_task(synced(real_db, google_egress, at, clock))
    olga_round: asyncio.Task[object] | None = None
    try:
        await asyncio.wait_for(holds_link.wait(), timeout=10)
        olga_round = asyncio.create_task(synced(real_db, google_egress, olga, clock))
        for _ in range(500):  # Olga's deletion waits for the copy's event link
            if olga_round.done() or await _waiting_on_a_lock(real_db):
                break
            await asyncio.sleep(0.01)
        assert not olga_round.done(), "the deletion never waited"
    finally:
        go.set()
    tasks = [anna_round] if olga_round is None else [anna_round, olga_round]
    outcomes = await asyncio.wait_for(asyncio.gather(*tasks, return_exceptions=True), timeout=30)
    assert [getattr(o, "outcome", repr(o)) for o in outcomes] == ["synced", "synced"]
    assert await event_links(real_db, at.link_id) == []


async def test_a_round_a_deadlock_ended_passes_on_its_retry(
    real_db: RealDb,
    google_egress: GoogleStub,
    oauth_stub: OAuthStub,
    clock: SettableClock,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Should PostgreSQL still end one transaction of a circle (a page's items in one
    transaction against another person's), the round fails once and its retry deletes
    the event and keeps its copy to delete."""
    olga_id = await user_id(real_db, real_db.owner_email)
    anna = await user_id(real_db, real_db.member_email)
    olga = await google_for(
        real_db, google_egress, oauth_stub, clock, olga_id, "olga@x.com", target=False
    )
    at = await google_for(real_db, google_egress, oauth_stub, clock, anna, "anna@x.com")
    event_id = await make_event(real_db, olga.calendar_id, olga_id, "Runde", SINGLE)
    await invite(real_db, event_id, [anna])
    await synced(real_db, google_egress, olga, clock)
    await synced(real_db, google_egress, at, clock)
    google_egress.state.remove(olga.remote, CalendarEventLink.remote_id_for(event_id, 0))
    hold = pull_item.hold_copies
    calls = 0

    async def deadlocked(*args: object) -> None:
        nonlocal calls
        calls += 1
        if calls == 1:
            raise OperationalError("SELECT …", {}, Exception("deadlock detected"))
        await hold(*args)  # type: ignore[arg-type]

    monkeypatch.setattr(pull_item, "hold_copies", deadlocked)
    assert (await synced(real_db, google_egress, olga, clock)).outcome == "failed"
    clock.advance(timedelta(minutes=2))
    assert (await synced(real_db, google_egress, olga, clock)).outcome == "synced"
    assert (await synced(real_db, google_egress, at, clock)).outcome == "synced"
    assert masters_in(google_egress, at.remote) == {}  # the copy went too
