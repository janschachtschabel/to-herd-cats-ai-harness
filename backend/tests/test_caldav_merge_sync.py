"""Review M10b-B-2 and B-1 on CalDAV, against the stub: a push writes over the text it
last read (kept per event link, never above 256 KiB, never for busy-only), a link read
before keeps nothing and reads the resource first, an attendee we add goes with
`SCHEDULE-AGENT=CLIENT` and the server's stay as they were (ruling on the re-check); a
copy goes whole with its account's mark, another account's
copy is never taken in as an event, and a copy's id held by another object is
refused, never written over."""

from datetime import UTC, datetime

from sqlalchemy import select, update

from app.modules.calendars.attendee_lists import Invitee, Kind
from app.modules.calendars.ical.drafts import AttendeeDraft, Response
from app.modules.calendars.invitations import InvitationService
from app.modules.calendars.sync import remote_ids
from app.modules.calendars.sync.caldav import merge, resources
from app.modules.calendars.sync.caldav.provider import CalDavProvider
from app.modules.calendars.sync.engine import sync_account
from app.modules.calendars.sync.local import person
from app.modules.calendars.sync.models import (
    CalendarAccount,
    CalendarEventLink,
    LinkMode,
)
from app.modules.calendars.sync.pull_item import FOREIGN_COPY
from tests.factories_calendar_sync import change, clock, draft, drain, fake, linked, masters
from tests.factories_copies import SINGLE, invite, local_calendar, make_event, user_id
from tests.real_db import RealDb
from tests.support.caldav_stub import WORK, CalDavStub
from tests.support.clock import SettableClock

__all__ = ["clock", "fake"]  # fixtures (`fake` sets the secret key)

NOW = datetime(2026, 11, 20, 8, 0, tzinfo=UTC)
RICH = (
    "BEGIN:VCALENDAR\r\nVERSION:2.0\r\nPRODID:-//x//y//EN\r\n"
    "BEGIN:VEVENT\r\nUID:rich\r\nDTSTAMP:20261120T080000Z\r\n"
    "DTSTART:20261123T090000Z\r\nDTEND:20261123T100000Z\r\n"
    "SUMMARY:Kundentermin\r\nCATEGORIES:Kunde\r\nURL:https://meet.example.org/raum-7\r\n"
    "X-OTHER-APP:bleibt\r\nORGANIZER:mailto:anna@example.com\r\n"
    "ATTENDEE;CN=Gast;PARTSTAT=ACCEPTED:mailto:gast@example.org\r\n"
    "END:VEVENT\r\nEND:VCALENDAR\r\n"
)


async def _texts(real_db: RealDb, link_id: object) -> list[str | None]:
    async with real_db.database.session_factory() as session:
        found = await session.scalars(
            select(CalendarEventLink.remote_text).where(CalendarEventLink.link_id == link_id)
        )
        return list(found.all())


async def test_a_push_writes_over_the_text_it_read_and_schedules_nobody(
    real_db: RealDb, fake: object, caldav_egress: CalDavStub, clock: SettableClock
) -> None:
    state = caldav_egress.state
    state.put("rich.ics", RICH.encode())
    at = await linked(real_db, None, clock, remote=state.url(WORK), origins=[state.origin])
    provider = CalDavProvider(clock=clock)
    await sync_account(real_db.database, at.account_id, provider, clock)
    [read] = await _texts(real_db, at.link_id)
    assert read is not None and "X-OTHER-APP:bleibt" in read  # the text as read, kept
    [event] = await masters(real_db, at.calendar_id)
    await change(real_db, event.id, title="Kundentermin, neu")  # read whole: not lossy
    gets = len(state.requests("GET"))
    result = await sync_account(real_db.database, at.account_id, provider, clock)
    assert result.counts["pushed"] == 1
    assert len(state.requests("GET")) == gets  # the kept text, not read again
    body = state.calendars[WORK].live()["rich.ics"].body
    for kept in (b"CATEGORIES:Kunde", b"meet.example.org", b"X-OTHER-APP:bleibt"):
        assert kept in body
    assert b"Kundentermin\\, neu" in body
    [vevent] = [c for c in merge.parse(body.decode()).children if c.name == "VEVENT"]
    attendees = [line for line in vevent.lines if line.startswith("ATTENDEE")]
    assert attendees == ["ATTENDEE;CN=Gast;PARTSTAT=ACCEPTED:mailto:gast@example.org"]
    [text] = await _texts(real_db, at.link_id)
    assert text is not None and "Kundentermin\\, neu" in text  # what was written, kept


async def test_a_link_read_before_reads_the_resource_once_before_it_writes(
    real_db: RealDb, fake: object, caldav_egress: CalDavStub, clock: SettableClock
) -> None:
    state = caldav_egress.state
    state.put("rich.ics", RICH.encode())
    at = await linked(real_db, None, clock, remote=state.url(WORK), origins=[state.origin])
    provider = CalDavProvider(clock=clock)
    await sync_account(real_db.database, at.account_id, provider, clock)
    async with real_db.database.session_factory() as session, session.begin():
        await session.execute(update(CalendarEventLink).values(remote_text=None))
    [event] = await masters(real_db, at.calendar_id)
    await change(real_db, event.id, title="Neu")
    gets = len(state.requests("GET"))
    await sync_account(real_db.database, at.account_id, provider, clock)
    assert len(state.requests("GET")) == gets + 1
    assert b"X-OTHER-APP:bleibt" in state.calendars[WORK].live()["rich.ics"].body


async def test_busy_only_keeps_no_text(
    real_db: RealDb, fake: object, caldav_egress: CalDavStub, clock: SettableClock
) -> None:
    state = caldav_egress.state
    state.put("rich.ics", RICH.encode())
    at = await linked(
        real_db,
        None,
        clock,
        remote=state.url(WORK),
        origins=[state.origin],
        mode=LinkMode.BUSY_ONLY,
    )
    await sync_account(real_db.database, at.account_id, CalDavProvider(clock=clock), clock)
    assert await _texts(real_db, at.link_id) == [None]


async def test_only_an_attendee_added_here_goes_with_schedule_agent_client(
    real_db: RealDb, fake: object, caldav_egress: CalDavStub, clock: SettableClock
) -> None:
    state = caldav_egress.state
    at = await linked(real_db, None, clock, remote=state.url(WORK), origins=[state.origin])
    provider = CalDavProvider(clock=clock)
    await sync_account(real_db.database, at.account_id, provider, clock)
    guest = AttendeeDraft("gast@example.org", name="Gast", response=Response.NEEDS_ACTION)
    state.put("gast.ics", resources.to_ics(draft("Mit Gast", attendees=(guest,)), now=NOW))
    await sync_account(real_db.database, at.account_id, provider, clock)
    [event] = await masters(real_db, at.calendar_id)
    wanted = [
        Invitee(Kind.EMAIL, email="gast@example.org", name="Gast"),
        Invitee(Kind.EMAIL, email="neu@example.org", name="Neu"),
    ]
    async with real_db.database.session_factory() as session, session.begin():
        actor = await person(session, event.organizer_id)
        await InvitationService(session).set_attendees(
            actor, event.id, wanted, version=event.version
        )
    await drain(real_db)
    await sync_account(real_db.database, at.account_id, provider, clock)
    body = state.calendars[WORK].live()["gast.ics"].body.decode().replace("\r\n ", "")
    attendees = [line for line in body.split("\r\n") if line.startswith("ATTENDEE")]
    assert len(attendees) == 2
    [theirs] = [line for line in attendees if "gast@" in line]
    [ours] = [line for line in attendees if "neu@" in line]
    assert "SCHEDULE-AGENT" not in theirs  # the server's line, as it wrote it
    assert "SCHEDULE-AGENT=CLIENT" in ours  # added here: no server schedules it


async def _copy_target(real_db: RealDb, at_account: object, link_id: object) -> None:
    async with real_db.database.session_factory() as session, session.begin():
        account = await session.get(CalendarAccount, at_account)
        assert account is not None
        account.copy_link_id = link_id  # type: ignore[assignment]


async def test_a_copy_goes_whole_with_its_mark_and_another_accounts_is_not_taken_in(
    real_db: RealDb, fake: object, caldav_egress: CalDavStub, clock: SettableClock
) -> None:
    state = caldav_egress.state
    organiser = await user_id(real_db, real_db.owner_email)
    anna = await user_id(real_db, real_db.member_email)
    event_id = await make_event(
        real_db, await local_calendar(real_db, organiser), organiser, "Treffen", SINGLE
    )
    at = await linked(real_db, None, clock, remote=state.url(WORK), origins=[state.origin])
    await invite(real_db, event_id, [anna])
    await _copy_target(real_db, at.account_id, at.link_id)
    provider = CalDavProvider(clock=clock)
    await sync_account(real_db.database, at.account_id, provider, clock)
    copy = remote_ids.copy_id(at.account_id, event_id, 0)
    body = state.calendars[WORK].live()[f"{copy}.ics"].body
    assert merge.copy_mark(body) == remote_ids.owner_mark(at.account_id)
    # Another account's copy in the same remote calendar (a shared one) is not hers.
    other = body.replace(remote_ids.owner_mark(at.account_id).encode(), b"0" * 32).replace(
        b"UID:", b"UID:x-"
    )
    state.put("theirs.ics", other)
    result = await sync_account(real_db.database, at.account_id, provider, clock)
    assert result.counts[FOREIGN_COPY] == 1
    assert await masters(real_db, at.calendar_id) == []


async def test_a_copys_id_held_by_another_object_is_refused(
    real_db: RealDb, fake: object, caldav_egress: CalDavStub, clock: SettableClock
) -> None:
    state = caldav_egress.state
    organiser = await user_id(real_db, real_db.owner_email)
    anna = await user_id(real_db, real_db.member_email)
    event_id = await make_event(
        real_db, await local_calendar(real_db, organiser), organiser, "Treffen", SINGLE
    )
    at = await linked(real_db, None, clock, remote=state.url(WORK), origins=[state.origin])
    provider = CalDavProvider(clock=clock)
    await sync_account(real_db.database, at.account_id, provider, clock)
    copy = remote_ids.copy_id(at.account_id, event_id, 0)
    await invite(real_db, event_id, [anna])
    await _copy_target(real_db, at.account_id, at.link_id)
    squatter = resources.to_ics(draft("Fremd", uid="fremd"), now=NOW)

    async def squat(*_: object) -> None:  # made there between the read and the send
        if f"{copy}.ics" not in state.calendars[WORK].members:
            state.put(f"{copy}.ics", squatter)

    real_put = provider.put

    async def put(*args: object, **kwargs: object) -> object:
        await squat()
        return await real_put(*args, **kwargs)  # type: ignore[arg-type]

    provider.put = put  # type: ignore[method-assign]
    result = await sync_account(real_db.database, at.account_id, provider, clock)
    assert result.counts[remote_ids.ID_TAKEN] == 1
    assert state.calendars[WORK].live()[f"{copy}.ics"].body == squatter
