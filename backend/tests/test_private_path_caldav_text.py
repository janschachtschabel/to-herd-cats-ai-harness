"""The CalDAV text a link keeps (review M10b-B-2, re-check RC-M10b-7):
`calendar_event_link.remote_text` holds a resource as the server wrote it, things we do
not model included. It is content: no answer, export, audit entry, outbox event or log
line carries it, for her or anyone else; it goes with its event link (unlinking, a
mode change, the event deleted); a resource over 256 KiB and texts beyond a link's
32 MiB are not kept (the event is read lossily instead)."""

import uuid

import pytest
from sqlalchemy import func, inspect, select

from app.core.outbox import EventOutbox
from app.modules.audit.models import AuditLog
from app.modules.calendars.sync import text_room
from app.modules.calendars.sync.caldav import merge
from app.modules.calendars.sync.caldav.provider import CalDavProvider
from app.modules.calendars.sync.engine import sync_account
from app.modules.calendars.sync.models import CalendarEventLink
from tests.factories import login
from tests.factories_calendar_sync import Linked, clock, fake, link_of, linked, masters
from tests.real_db import MakeRealClient, RealDb
from tests.support.caldav_stub import WORK, CalDavStub
from tests.support.clock import SettableClock

__all__ = ["clock", "fake"]  # fixtures (`fake` sets the secret key)


def _resource(uid: str, marker: str, padding: str = "") -> bytes:
    return (
        "BEGIN:VCALENDAR\r\nVERSION:2.0\r\nPRODID:-//x//y//EN\r\n"
        f"BEGIN:VEVENT\r\nUID:{uid}\r\nDTSTAMP:20261120T080000Z\r\n"
        "DTSTART:20261123T090000Z\r\nDTEND:20261123T100000Z\r\nSUMMARY:Termin\r\n"
        f"X-GEHEIM:{marker}\r\nURL:https://meet.example.org/{marker}\r\n{padding}"
        "END:VEVENT\r\nEND:VCALENDAR\r\n"
    ).encode()


async def _read(real_db: RealDb, state: object, clock: SettableClock) -> Linked:
    at = await linked(
        real_db,
        None,
        clock,
        remote=state.url(WORK),  # type: ignore[attr-defined]
        origins=[state.origin],  # type: ignore[attr-defined]
    )
    await sync_account(real_db.database, at.account_id, CalDavProvider(clock=clock), clock)
    return at


async def _texts(real_db: RealDb) -> list[tuple[str | None, bool]]:
    async with real_db.database.session_factory() as session:
        found = await session.execute(
            select(CalendarEventLink.remote_text, CalendarEventLink.lossy).order_by(
                CalendarEventLink.remote_id
            )
        )
        return [(text, lossy) for text, lossy in found.all()]


async def test_no_answer_audit_outbox_or_log_carries_the_kept_text(
    real_db: RealDb,
    fake: object,
    caldav_egress: CalDavStub,
    clock: SettableClock,
    make_real_client: MakeRealClient,
    caplog: pytest.LogCaptureFixture,
) -> None:
    marker = f"geheim-{uuid.uuid4().hex}"
    caldav_egress.state.put("termin.ics", _resource("termin", marker))
    at = await _read(real_db, caldav_egress.state, clock)
    [(text, _)] = await _texts(real_db)
    assert text is not None and marker in text  # kept, so the proof below means something
    [event] = await masters(real_db, at.calendar_id)
    member = await make_real_client()
    await login(member, real_db.member_email)
    admin = await make_real_client()
    await login(admin, real_db.owner_email)  # an admin, on the named way
    asked = [
        (member, f"/api/events/{event.id}"),
        (member, f"/api/events/{event.id}.ics"),
        (member, f"/api/calendars/{at.calendar_id}/export.ics"),
        (member, f"/api/calendar/accounts/{at.account_id}/links"),
        (member, "/api/calendar/accounts"),
        (member, f"/api/calendar/accounts/{at.account_id}"),
        (member, "/api/calendar/conflicts"),
        (member, "/api/activity"),
        (admin, f"/api/events/{event.id}"),
        (admin, "/api/admin/calendar/accounts"),
    ]
    for client, path in asked:
        answer = await client.get(path)
        assert answer.status_code == 200, (path, answer.status_code)
        assert marker not in answer.text, path
    async with real_db.database.session_factory() as session:
        audits = (await session.scalars(select(AuditLog.details))).all()
        payloads = (await session.scalars(select(EventOutbox.payload))).all()
    assert all(marker not in str(row) for row in [*audits, *payloads])
    assert marker not in caplog.text
    async with real_db.database.session_factory() as session:
        [loaded] = (await session.scalars(select(CalendarEventLink))).all()
    assert "remote_text" in inspect(loaded).unloaded  # deferred: loaded only to merge
    assert marker not in repr(loaded)


async def test_the_text_goes_with_its_link_and_a_mode_change(
    real_db: RealDb,
    fake: object,
    caldav_egress: CalDavStub,
    clock: SettableClock,
    make_real_client: MakeRealClient,
) -> None:
    caldav_egress.state.put("termin.ics", _resource("termin", "eins"))
    at = await _read(real_db, caldav_egress.state, clock)
    member = await make_real_client()
    await login(member, real_db.member_email)
    version = (await link_of(real_db, at.link_id)).version
    changed = await member.patch(
        f"/api/calendar/links/{at.link_id}", json={"mode": "read_only", "version": version}
    )
    assert changed.status_code == 200, changed.text
    assert await _texts(real_db) == []  # read anew: emptied, nothing kept
    await sync_account(real_db.database, at.account_id, CalDavProvider(clock=clock), clock)
    assert await _texts(real_db) == [(None, False)]  # a read-only link keeps no text
    gone = await member.delete(f"/api/calendar/links/{at.link_id}", params={"keep_events": True})
    assert gone.status_code == 204, gone.text
    assert await _texts(real_db) == []


async def test_the_text_goes_with_its_event(
    real_db: RealDb, fake: object, caldav_egress: CalDavStub, clock: SettableClock
) -> None:
    state = caldav_egress.state
    state.put("termin.ics", _resource("termin", "eins"))
    at = await _read(real_db, state, clock)
    assert [text is not None for text, _ in await _texts(real_db)] == [True]
    state.remove("termin.ics")  # deleted at the server: the event goes outright here
    await sync_account(real_db.database, at.account_id, CalDavProvider(clock=clock), clock)
    assert await masters(real_db, at.calendar_id) == []
    assert await _texts(real_db) == []


async def test_a_resource_over_256_kib_is_read_lossily_and_not_kept(
    real_db: RealDb, fake: object, caldav_egress: CalDavStub, clock: SettableClock
) -> None:
    padding = "".join(f"X-FUELL-{n}:{'x' * 60}\r\n" for n in range(4_500))
    body = _resource("gross", "gross", padding)
    assert len(body) > merge.MAX_BASE_BYTES
    caldav_egress.state.put("gross.ics", body)
    await _read(real_db, caldav_egress.state, clock)
    assert await _texts(real_db) == [(None, True)]


async def test_beyond_a_links_sum_further_texts_are_lossy_instead_of_kept(
    real_db: RealDb,
    fake: object,
    caldav_egress: CalDavStub,
    clock: SettableClock,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    first, second = _resource("a", "eins"), _resource("b", "zwei")
    monkeypatch.setattr(text_room, "LINK_TEXT_BYTES", len(first))  # room for one
    caldav_egress.state.put("a.ics", first)
    caldav_egress.state.put("b.ics", second)
    await _read(real_db, caldav_egress.state, clock)
    kept = await _texts(real_db)
    assert sorted(text is not None for text, _ in kept) == [False, True]  # one has room
    assert [lossy for text, lossy in kept if text is None] == [True]
    async with real_db.database.session_factory() as session:
        total = await session.scalar(
            select(func.sum(func.octet_length(CalendarEventLink.remote_text)))
        )
    assert total is not None and total <= text_room.LINK_TEXT_BYTES
