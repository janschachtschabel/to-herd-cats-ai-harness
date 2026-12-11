"""Module review M10b, area A (sync core and mirror copies): proofs of its findings.
Each fails on the branch as reviewed (85037bd)."""

import json
import uuid
from datetime import timedelta
from typing import Any

import pytest
from sqlalchemy import event as sa_event
from sqlalchemy import text

from app.core.errors import Conflict
from app.modules.calendars.attendee_models import Response
from app.modules.calendars.sync import copies, remote_deletions, remote_ids
from app.modules.calendars.sync.copy_repository import CopyRepository
from app.modules.calendars.sync.copy_target import set_copy_target
from app.modules.calendars.sync.engine import Outcome
from app.modules.calendars.sync.links import LinkService
from app.modules.calendars.sync.local import person
from app.modules.calendars.sync.models import CalendarAccount, LinkMode
from app.worker.upkeep import remove_expired
from tests.factories_calendar_sync import (
    clock,
    delete,
    draft,
    fake,
    link_of,
    linked,
    masters,
    rows_in,
    sync,
)
from tests.factories_copies import (
    SINGLE,
    answer,
    google_for,
    invite,
    local_calendar,
    make_event,
    masters_in,
    response_of,
    synced,
    user_id,
)
from tests.factories_google import _google_stub, _oauth_stub, google_egress, google_stub, oauth_stub
from tests.real_db import RealDb
from tests.support.clock import SettableClock
from tests.support.fake_calendar_provider import FakeCalendarProvider
from tests.support.google_calendar_stub import GoogleStub
from tests.support.oauth_stub import OAuthStub

__all__ = [
    "_google_stub",
    "_oauth_stub",
    "clock",
    "fake",
    "google_egress",
    "google_stub",
    "oauth_stub",
]


async def test_a1_a_waiting_deletion_never_deletes_the_copy_made_anew_under_its_id(
    real_db: RealDb, google_egress: GoogleStub, oauth_stub: OAuthStub, clock: SettableClock
) -> None:
    """A copy withdrawn keeps its remote object to delete (`calendar_remote_deletion`).
    While that deletion waits (RC16-3: a transient failure leaves the row and the round
    goes on to push), the copy comes due again and is made anew under the same remote
    id (generation 0). The next round works the old row off: it deletes the new copy,
    reads the deletion back and declines for her (R16-2 again)."""
    stub = google_egress
    organiser = await user_id(real_db, real_db.owner_email)
    anna = await user_id(real_db, real_db.member_email)
    at = await google_for(real_db, stub, oauth_stub, clock, anna, "anna@x.com")
    event_id = await make_event(
        real_db, await local_calendar(real_db, organiser), organiser, "Runde", SINGLE
    )
    await invite(real_db, event_id, [anna])
    await synced(real_db, stub, at, clock)
    rid = remote_ids.copy_id(at.account_id, event_id, 0)  # a copy's id names the account
    assert rid in masters_in(stub, at.remote)

    await answer(real_db, event_id, anna, Response.DECLINED)  # no longer due
    stub.state.fail(503, method="DELETE")  # Google cannot take the deletion just now
    result = await synced(real_db, stub, at, clock)
    assert result.counts[remote_deletions.WAITING] == 1

    await answer(real_db, event_id, anna, Response.ACCEPTED)  # due again
    stub.state.fail(503, method="DELETE")
    result = await synced(real_db, stub, at, clock)
    assert result.outcome == Outcome.SYNCED
    assert rid in masters_in(stub, at.remote)  # made anew under the same id

    await synced(real_db, stub, at, clock)  # the old deletion goes through now
    await synced(real_db, stub, at, clock)
    assert await response_of(real_db, event_id, anna) == Response.ACCEPTED
    held = masters_in(stub, at.remote)
    assert len(held) == 1  # her copy is still there (under whatever id)


async def test_a1_a_backlog_of_deletions_never_deletes_copies_made_anew(
    real_db: RealDb,
    fake: FakeCalendarProvider,
    clock: SettableClock,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The same without any failure: more kept deletions than one `work_off` takes
    (`BATCH`, 100; 2 here). She clears her copy target and chooses it again: the round
    deletes the first batch, its push makes every copy anew under the same remote ids
    (generation 0), and its last `work_off` (and the next rounds') delete those new
    copies by the rows still kept. Read back, each is her decline."""
    monkeypatch.setattr(remote_deletions, "BATCH", 2)
    organiser = await user_id(real_db, real_db.owner_email)
    at = await linked(real_db, fake, clock)
    theirs = await local_calendar(real_db, organiser)
    events = [await make_event(real_db, theirs, organiser, f"Runde {n}", SINGLE) for n in range(5)]
    for event_id in events:
        await invite(real_db, event_id, [at.user_id])

    async def target(link_id: uuid.UUID | None) -> None:
        async with real_db.database.session_factory() as session, session.begin():
            account = await session.get(CalendarAccount, at.account_id)
            assert account is not None
            actor = await person(session, at.user_id)
            await set_copy_target(
                session, actor, at.account_id, link_id, version=account.version, clock=clock
            )

    await target(at.link_id)
    await sync(real_db, fake, at, clock)
    await sync(real_db, fake, at, clock)  # its own copies read back: the token is past them
    assert len(fake.live(at.remote)) == 5
    await target(None)
    await target(at.link_id)
    for _ in range(6):
        await sync(real_db, fake, at, clock)
    answers = [await response_of(real_db, event_id, at.user_id) for event_id in events]
    assert (len(fake.live(at.remote)), answers) == (5, [Response.NEEDS_ACTION] * 5)


async def test_a2_a_link_turned_read_only_mirrors_the_remote_calendar_again(
    real_db: RealDb, fake: FakeCalendarProvider, clock: SettableClock
) -> None:
    """A `two_way` link turned `read_only` while a change made here was not yet sent
    (the account backed off, paused, refused, or just the seconds before its round):
    nothing sends it any more (`push_link`, `marks` serve `two_way` only) and nothing
    reads the remote state over it (it did not change there). A deletion made here
    stays for good: the read-only mirror lacks an event its provider holds, nobody can
    put it back (409 `calendar.read_only`), and the tombstone is spared by the upkeep
    for ever (`unsent_deletion`: its event link is never `synced` again)."""
    at = await linked(real_db, fake, clock)
    fake.add(at.remote, draft("Dort"))
    await sync(real_db, fake, at, clock)
    [event] = await masters(real_db, at.calendar_id)
    await delete(real_db, event.id)  # here, not yet sent
    async with real_db.database.session_factory() as session, session.begin():
        actor = await person(session, at.user_id)
        link = await link_of(real_db, at.link_id)
        await LinkService(session, between=session.commit, clock=clock).set_mode(
            actor, at.link_id, LinkMode.READ_ONLY, link.version
        )
    for _ in range(3):
        await sync(real_db, fake, at, clock)
    assert len(fake.live(at.remote)) == 1  # the provider still holds it
    later = clock.now() + timedelta(days=31)
    async with real_db.database.session_factory() as session, session.begin():
        await remove_expired(session, "calendar_event", later, 100)
    rows = await rows_in(real_db, at.calendar_id)
    assert [(r.title, r.deleted_at is None) for r in rows] == [("Dort", True)]


OTHERS = 20_000
_FILL = """
insert into calendar_event (id, org_id, calendar_id, space_id, uid, title, starts_at, ends_at,
    tzid, status, visibility, busy, organizer_type, organizer_id, version, recurs_until)
select gen_random_uuid(), c.org_id, c.id, c.space_id, 'u' || g, 't',
    now() + (g || ' minutes')::interval, now() + (g || ' minutes')::interval + interval '1 hour',
    'UTC', 'confirmed', 'default', true, 'user', :organiser, 1,
    now() + (g || ' minutes')::interval + interval '1 hour'
from calendar c, generate_series(1, :n) g where c.id = :calendar
"""


def _scanned(plan: dict[str, Any]) -> int:
    """The rows every scan of `calendar_event` read (returned or filtered out)."""
    own = 0
    if plan.get("Relation Name") == "calendar_event":
        loops = plan.get("Actual Loops", 1)
        own = (plan.get("Actual Rows", 0) + plan.get("Rows Removed by Filter", 0)) * loops
    return own + sum(_scanned(child) for child in plan.get("Plans", []))


async def test_a3_the_copies_due_are_found_without_reading_every_event(
    real_db: RealDb, fake: FakeCalendarProvider, clock: SettableClock
) -> None:
    """Every round of an account with a copy target asks `CopyRepository.due` (the
    push, and `_finish` once more), usually to find nothing. The statement orders by
    the event's id with a limit and its conditions (sight, takes part) are ORs of
    subqueries, so PostgreSQL walks `pk_calendar_event` and filters: with nothing due it
    reads every event of the installation (other people's, other organisations' too),
    each round of each such account."""
    at = await linked(real_db, fake, clock)
    owner = await user_id(real_db, real_db.owner_email)
    theirs = await local_calendar(real_db, owner)  # nothing of it concerns the member
    fill = {"organiser": owner, "calendar": theirs, "n": OTHERS}
    try:
        async with real_db.database.session_factory() as session, session.begin():
            account = await session.get(CalendarAccount, at.account_id)
            assert account is not None
            account.copy_link_id = at.link_id
            await session.execute(text(_FILL), fill)
        async with real_db.database.session_factory() as session, session.begin():
            await session.execute(text("analyze calendar_event"))
        sent: list[tuple[str, Any]] = []
        async with real_db.database.session_factory() as session:
            actor = await person(session, at.user_id)
            connection = await session.connection()

            @sa_event.listens_for(connection.sync_connection, "before_cursor_execute")
            def note(_c: Any, _cur: Any, statement: str, parameters: Any, *_: Any) -> None:
                sent.append((statement, parameters))

            assert await copies.due_for(session, actor, at.account_id, clock.now(), 200) == []
            due = sent[-1]
            # every new remote event of the copy target is matched by its UID
            repo = CopyRepository(session, at.org_id)
            assert await repo.match(actor, at.link_id, "none@remote.example.com") is None
            matched = sent[-1]
            raw = await connection.get_raw_connection()
            read = []
            for statement, parameters in (due, matched):
                explained = await raw.driver_connection.fetchval(  # type: ignore[union-attr]
                    "EXPLAIN (ANALYZE, FORMAT JSON) " + statement, *parameters
                )
                [top] = json.loads(explained) if isinstance(explained, str) else explained
                read.append(_scanned(top["Plan"]))
        assert [n < OTHERS // 10 for n in read] == [True, True], read
    finally:
        async with real_db.database.session_factory() as session, session.begin():
            await session.execute(
                text("delete from calendar_event where calendar_id = :c"), {"c": theirs}
            )


async def test_a4_an_admins_event_in_her_linked_calendar_is_not_sent_in_her_name(
    real_db: RealDb, google_egress: GoogleStub, oauth_stub: OAuthStub, clock: SettableClock
) -> None:
    """An admin writes, on the named way (`calendar.admin_write`), an event with an
    outside address into another person's `two_way` linked calendar. The push takes
    every row of the calendar she sees in full, whoever organises it: it goes to her
    Google account as hers (`organiser_is_self`), and Google invites the address in
    her name (`sendUpdates=all`)."""
    stub = google_egress
    admin = await user_id(real_db, real_db.owner_email)
    anna = await user_id(real_db, real_db.member_email)
    at = await google_for(real_db, stub, oauth_stub, clock, anna, "anna@x.com", target=False)
    with pytest.raises(Conflict) as refused:  # the fix (ruling A-4): only she writes there
        event_id = await make_event(real_db, at.calendar_id, admin, "Vom Admin", SINGLE)
        await invite(real_db, event_id, [], emails=("gast@outside.example.com",))
    assert (refused.value.code, refused.value.details) == (
        "calendar.read_only",
        {"reason": "linked_elsewhere"},
    )
    await synced(real_db, stub, at, clock)
    sent = [r for r in stub.state.requests("POST") if "/events" in r.path]
    assert (masters_in(stub, at.remote), [r.query for r in sent]) == ({}, [])
