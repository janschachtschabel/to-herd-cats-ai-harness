"""Re-check of the M10b fix wave: new findings, each proven by a failing test."""

import pytest
from sqlalchemy import select, update

from app.core.errors import Conflict
from app.modules.calendars.attendee_models import Response
from app.modules.calendars.events import EventService, NewEvent
from app.modules.calendars.sync import marks, remote_deletions, remote_ids
from app.modules.calendars.sync.caldav import merge
from app.modules.calendars.sync.caldav.provider import CalDavProvider
from app.modules.calendars.sync.engine import sync_account
from app.modules.calendars.sync.local import person
from app.modules.calendars.sync.models import (
    CalendarAccount,
    CalendarEventLink,
    CalendarLink,
    EventLinkState,
    LinkStatus,
)
from app.modules.calendars.sync.provider import Unavailable
from tests.factories_calendar_sync import account_of, change, clock, fake, linked, masters, sync
from tests.factories_copies import (
    SINGLE,
    answer,
    invite,
    local_calendar,
    make_event,
    response_of,
    user_id,
)
from tests.real_db import RealDb
from tests.support.caldav_stub import WORK, CalDavStub
from tests.support.clock import SettableClock
from tests.support.fake_calendar_provider import FakeCalendarProvider

__all__ = ["clock", "fake"]  # fixtures (`fake` sets the secret key)

LONG = "Protokoll " * 2_500  # 25,000 characters: beyond the 20,000 a text keeps here


def _resource(extra: str = "") -> bytes:
    return (
        "BEGIN:VCALENDAR\r\nVERSION:2.0\r\nPRODID:-//x//y//EN\r\n"
        "BEGIN:VEVENT\r\nUID:lang\r\nDTSTAMP:20261120T080000Z\r\n"
        "DTSTART:20261123T090000Z\r\nDTEND:20261123T100000Z\r\n"
        f"SUMMARY:Lang\r\nDESCRIPTION:{LONG}\r\n{extra}"
        "END:VEVENT\r\nEND:VCALENDAR\r\n"
    ).encode()


async def test_rc1_a_busy_change_of_a_lossy_caldav_event_never_cuts_its_text_at_the_server(
    real_db: RealDb, fake: object, caldav_egress: CalDavStub, clock: SettableClock
) -> None:
    """RC-M10b-1: the read cut the description (`ical.text_cut`), so the event is lossy
    and takes only `busy` here. Changing `busy` must not write the cut text over the
    server's (the ruling on B-2: never take away what the read left out)."""
    state = caldav_egress.state
    state.put("lang.ics", _resource())
    at = await linked(real_db, None, clock, remote=state.url(WORK), origins=[state.origin])
    provider = CalDavProvider(clock=clock)
    await sync_account(real_db.database, at.account_id, provider, clock)
    async with real_db.database.session_factory() as session:
        [lossy] = (await session.scalars(select(CalendarEventLink.lossy))).all()
    assert lossy  # as the fix rules: a cut text is a lossy read
    [event] = await masters(real_db, at.calendar_id)
    await change(real_db, event.id, busy=False)  # the one change a lossy event takes
    result = await sync_account(real_db.database, at.account_id, provider, clock)
    assert result.counts["pushed"] == 1
    body = state.calendars[WORK].live()["lang.ics"].body.decode().replace("\r\n ", "")
    assert "TRANSP:TRANSPARENT" in body
    assert LONG in body  # the server's text, whole


async def test_rc2_a_caldav_copy_made_anew_over_its_waiting_deletion_is_not_refused_for_good(
    real_db: RealDb, fake: object, caldav_egress: CalDavStub, clock: SettableClock
) -> None:
    """RC-M10b-2: M10b-A-1's route (a) on CalDAV. Her copy is withdrawn (she declines),
    its deletion fails once (the row waits), she accepts again: the copy is made anew
    under the same id and the kept deletion is forgotten (A-1). The member still lives
    at the server, so the create answers 412, which B-1's fix refuses for every copy
    (`copy_id_taken`); no later read lists the unchanged member, so the copy stays
    refused round after round and the server keeps a copy that is never written again."""
    state = caldav_egress.state
    organiser = await user_id(real_db, real_db.owner_email)
    anna = await user_id(real_db, real_db.member_email)
    event_id = await make_event(
        real_db, await local_calendar(real_db, organiser), organiser, "Treffen", SINGLE
    )
    at = await linked(real_db, None, clock, remote=state.url(WORK), origins=[state.origin])
    await invite(real_db, event_id, [anna])
    async with real_db.database.session_factory() as session, session.begin():
        account = await session.get(CalendarAccount, at.account_id)
        assert account is not None
        account.copy_link_id = at.link_id
    provider = CalDavProvider(clock=clock)
    await sync_account(real_db.database, at.account_id, provider, clock)
    name = f"{remote_ids.copy_id(at.account_id, event_id, 0)}.ics"
    assert name in state.calendars[WORK].live()

    await answer(real_db, event_id, anna, Response.DECLINED)  # no longer due
    real_delete = provider.delete

    async def unavailable(*_: object, **__: object) -> None:
        raise Unavailable("calendar_sync.http_503")  # the server cannot just now

    provider.delete = unavailable  # type: ignore[method-assign]
    result = await sync_account(real_db.database, at.account_id, provider, clock)
    assert result.counts[remote_deletions.WAITING] == 1

    await answer(real_db, event_id, anna, Response.ACCEPTED)  # due again
    await sync_account(real_db.database, at.account_id, provider, clock)  # still waiting
    provider.delete = real_delete  # type: ignore[method-assign]
    for _ in range(3):
        result = await sync_account(real_db.database, at.account_id, provider, clock)
    assert await response_of(real_db, event_id, anna) == Response.ACCEPTED
    assert result.counts[remote_ids.ID_TAKEN] == 0  # not refused round after round
    async with real_db.database.session_factory() as session:
        states = (await session.scalars(select(CalendarEventLink.state))).all()
    assert list(states) == [EventLinkState.SYNCED]  # her copy is hers again


async def test_rc4_a_refused_admin_is_not_told_the_state_of_her_link(
    real_db: RealDb, fake: FakeCalendarProvider, clock: SettableClock
) -> None:
    """RC-M10b-4: a link is its person's alone (task 13c: anyone else's, an admin's too,
    answers like an unknown id). The refusal of a write judges the link's state before
    it asks whose link it is, so an admin on the named way reads from `details.state`
    that her link is too large or gone at its provider."""
    at = await linked(real_db, fake, clock)
    admin = await user_id(real_db, real_db.owner_email)
    async with real_db.database.session_factory() as session, session.begin():
        await session.execute(
            update(CalendarLink).where(CalendarLink.id == at.link_id).values(state=LinkStatus.GONE)
        )
    async with real_db.database.session_factory() as session, session.begin():
        with pytest.raises(Conflict) as refused:
            await EventService(session).create(
                await person(session, admin), at.calendar_id, NewEvent("Neu", SINGLE)
            )
    assert refused.value.details == {"reason": "linked_elsewhere"}


def test_rc5_an_override_named_in_another_form_keeps_what_the_server_holds() -> None:
    """RC-M10b-5: the merge matches an override by the digits of its RECURRENCE-ID. A
    server that names the occurrence as an instant (`…Z`) where we write the series'
    wall time (`TZID=`) is not matched: the override goes as ours alone, so its guests'
    answers and everything we do not model are taken away there (B-2 again, for
    overrides)."""
    base = (
        "BEGIN:VCALENDAR\r\nVERSION:2.0\r\nPRODID:x\r\n"
        "BEGIN:VEVENT\r\nUID:a\r\nDTSTART;TZID=Europe/Berlin:20270104T100000\r\n"
        "RRULE:FREQ=DAILY\r\nSUMMARY:Serie\r\nEND:VEVENT\r\n"
        "BEGIN:VEVENT\r\nUID:a\r\nRECURRENCE-ID:20270105T090000Z\r\n"
        "DTSTART;TZID=Europe/Berlin:20270105T110000\r\nSUMMARY:Ausnahme\r\n"
        "X-CONFERENCE:bleibt\r\nATTENDEE;CN=Gast;PARTSTAT=ACCEPTED:mailto:gast@example.org\r\n"
        "END:VEVENT\r\nEND:VCALENDAR\r\n"
    )
    ours = (
        b"BEGIN:VCALENDAR\r\nVERSION:2.0\r\nPRODID:herd\r\n"
        b"BEGIN:VEVENT\r\nUID:a\r\nDTSTART;TZID=Europe/Berlin:20270104T100000\r\n"
        b"RRULE:FREQ=DAILY\r\nSUMMARY:Serie, neu\r\nEND:VEVENT\r\n"
        b"BEGIN:VEVENT\r\nUID:a\r\nRECURRENCE-ID;TZID=Europe/Berlin:20270105T100000\r\n"
        b"DTSTART;TZID=Europe/Berlin:20270105T110000\r\nSUMMARY:Ausnahme\r\n"
        b"ATTENDEE:mailto:gast@example.org\r\nEND:VEVENT\r\nEND:VCALENDAR\r\n"
    )
    written = merge.merged(base, ours, own=True).decode()
    assert "X-CONFERENCE:bleibt" in written
    assert "PARTSTAT=ACCEPTED" in written


async def test_rc6_an_invitation_made_while_her_round_ran_makes_the_account_due_at_once(
    real_db: RealDb,
    fake: FakeCalendarProvider,
    clock: SettableClock,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """RC-M10b-6: the deviation on M10b-A-3 option 3. A push that found every copy due
    lets the round skip its last look (`Round.copies_found_all`), "a new one wakes it
    (marks)". But a mark that falls while the round runs is overwritten by the round's
    end (`engine._finish` sets `next_sync_at`), so a copy that came due meanwhile waits
    a whole interval (R13b-10 again, for copies)."""
    monkeypatch.setattr(marks, "CLOCK", clock)
    organiser = await user_id(real_db, real_db.owner_email)
    theirs = await local_calendar(real_db, organiser)
    at = await linked(real_db, fake, clock)
    first = await make_event(real_db, theirs, organiser, "Erst", SINGLE)
    await invite(real_db, first, [at.user_id])
    async with real_db.database.session_factory() as session, session.begin():
        account = await session.get(CalendarAccount, at.account_id)
        assert account is not None
        account.copy_link_id = at.link_id
    invited: list[object] = []

    async def invite_meanwhile(name: str) -> None:
        if name == "put" and not invited:
            second = await make_event(real_db, theirs, organiser, "Währenddessen", SINGLE)
            await invite(real_db, second, [at.user_id])
            invited.append(second)

    fake.before_call = invite_meanwhile
    assert (await sync(real_db, fake, at, clock)).outcome == "synced"
    assert invited
    assert (await account_of(real_db, at.account_id)).next_sync_at == clock.now()
