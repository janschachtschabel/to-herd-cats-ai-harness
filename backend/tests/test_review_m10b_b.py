"""Module review M10b, area B (providers, access and their security): proofs. Each
test fails on the base it was written against (85037bd)."""

from dataclasses import replace
from datetime import UTC, datetime

from app.modules.calendars.ical.drafts import AttendeeDraft, Response
from app.modules.calendars.sync.caldav import resources
from app.modules.calendars.sync.caldav.provider import CalDavProvider
from app.modules.calendars.sync.engine import sync_account
from tests.factories_calendar_sync import change, clock, draft, fake, linked, masters
from tests.real_db import RealDb
from tests.support.caldav_stub import WORK, CalDavStub
from tests.support.clock import SettableClock

__all__ = ["clock", "fake"]  # fixtures (`fake` sets the secret key)

NOW = datetime(2026, 11, 20, 8, 0, tzinfo=UTC)


async def test_b2_a_caldav_push_keeps_the_answers_the_server_holds(
    real_db: RealDb, fake: object, caldav_egress: CalDavStub, clock: SettableClock
) -> None:
    """M10b-B-2: an event she organises at her CalDAV server, with a guest who
    accepted. She changes its title here; the PUT must not take the guest's answer
    and name away there (Google keeps its entries, `mapping_out.attendees_out`)."""
    state = caldav_egress.state
    guest = AttendeeDraft("gast@example.org", name="Gast Geber", response=Response.ACCEPTED)
    remote = replace(draft("Runde", uid="runde", attendees=(guest,)), organiser="anna@example.com")
    state.put("runde.ics", resources.to_ics(remote, now=NOW))
    assert b"PARTSTAT=ACCEPTED" in state.calendars[WORK].live()["runde.ics"].body
    at = await linked(real_db, None, clock, remote=state.url(WORK), origins=[state.origin])
    provider = CalDavProvider(clock=clock)
    await sync_account(real_db.database, at.account_id, provider, clock)
    [event] = await masters(real_db, at.calendar_id)
    await change(real_db, event.id, title="Runde, neu")
    result = await sync_account(real_db.database, at.account_id, provider, clock)
    assert result.counts["pushed"] == 1
    body = state.calendars[WORK].live()["runde.ics"].body
    assert b"Runde\\, neu" in body
    assert b"PARTSTAT=ACCEPTED" in body  # her guest's answer is still there
    assert b"Gast Geber" in body


def _worker_env_of_nodes() -> dict[str, object]:
    import yaml

    from tests.test_compose_wait import COMPOSE

    document = yaml.safe_load((COMPOSE / "compose.nodes.yml").read_text(encoding="utf-8"))
    return dict(document["services"]["worker"]["environment"])


def test_b3_the_worker_of_the_node_setups_knows_the_public_url() -> None:
    """M10b-B-3: a copy's link to its event (`copies.reference`) is made where copies
    are sent and marked: in the worker. `compose.nodes.yml` and the chart give
    `HERD_PUBLIC_URL` to the API and collab only, so with a separate worker no copy
    ever carries the link, whatever `docs/CALENDAR.md` ("Operation": chart `publicUrl`)
    says."""
    from pathlib import Path

    assert "HERD_PUBLIC_URL" in _worker_env_of_nodes()
    helpers = Path(__file__).resolve().parents[2] / "deploy/helm/to-herd-cats-ai/templates"
    text = (helpers / "_helpers.tpl").read_text(encoding="utf-8")
    worker = text.split('define "herd.workerOwnEnv"')[1].split("{{- end -}}")[0]
    assert "herd.publicUrlEnv" in worker


async def test_b4_a_server_that_answers_412_to_a_kept_deletion_does_not_fail_the_account(
    real_db: RealDb, fake: object, clock: SettableClock
) -> None:
    """M10b-B-4: a kept remote deletion (a withdrawn copy) is sent `If-Match`, and once
    more without when the precondition fails. A server that answers 412 to that one
    too (CalDAV `writes.delete` raises `PreconditionFailed` for any 412) is neither
    `Refused` nor `Unavailable`: the failure leaves `work_off`, before any link is
    read, in every round (re-check RC16-3 closed this for 403/405/423 only)."""
    from app.modules.calendars.sync import remote_deletions
    from app.modules.calendars.sync.engine import Outcome
    from app.modules.calendars.sync.provider import PreconditionFailed
    from app.modules.calendars.sync.remote_deletion_models import CalendarRemoteDeletion
    from tests.factories_calendar_sync import sync
    from tests.support.fake_calendar_provider import FakeCalendarProvider

    class Stubborn(FakeCalendarProvider):
        async def delete(self, *args: object, **kwargs: object) -> None:
            raise PreconditionFailed()

    provider = Stubborn()
    at = await linked(real_db, provider, clock)
    async with real_db.database.session_factory() as session, session.begin():
        session.add(
            CalendarRemoteDeletion(
                org_id=at.org_id,
                account_id=at.account_id,
                calendar_remote_id=at.remote,
                remote_id="a-copy",
                etag='"7"',
            )
        )
    provider.add(at.remote, draft("Dort"))
    result = await sync(real_db, provider, at, clock)
    assert result.outcome == Outcome.SYNCED  # the round reads on
    assert result.counts[remote_deletions.REFUSED] + result.counts[remote_deletions.WAITING] == 1
    assert [e.title for e in await masters(real_db, at.calendar_id)] == ["Dort"]


RICH = (
    "BEGIN:VCALENDAR\r\nVERSION:2.0\r\nPRODID:-//x//y//EN\r\n"
    "BEGIN:VEVENT\r\nUID:rich\r\nDTSTAMP:20261120T080000Z\r\n"
    "DTSTART:20261123T090000Z\r\nDTEND:20261123T100000Z\r\n"
    "SUMMARY:Kundentermin\r\n"
    "CATEGORIES:Kunde\r\n"
    "URL:https://meet.example.org/raum-7\r\n"
    "ATTACH:https://files.example.org/agenda.pdf\r\n"
    "END:VEVENT\r\nEND:VCALENDAR\r\n"
)


async def test_b2_a_caldav_push_never_takes_away_what_the_read_left_out(
    real_db: RealDb, fake: object, caldav_egress: CalDavStub, clock: SettableClock
) -> None:
    """M10b-B-2, the general form (the ruling on R14-3 for Google: what a read leaves
    out, a push never takes away; such an event is read-only here). A CalDAV PUT
    replaces the whole resource with what we model, so one changed title removes the
    link to the meeting, the attachment and the category at her server."""
    state = caldav_egress.state
    state.put("rich.ics", RICH.encode())
    at = await linked(real_db, None, clock, remote=state.url(WORK), origins=[state.origin])
    provider = CalDavProvider(clock=clock)
    await sync_account(real_db.database, at.account_id, provider, clock)
    [event] = await masters(real_db, at.calendar_id)
    try:
        await change(real_db, event.id, title="Kundentermin, neu")
    except Exception as refused:  # a fix may refuse the change (`lossy_read`) instead
        assert getattr(refused, "code", "") == "calendar_sync.lossy_read"
        return
    await sync_account(real_db.database, at.account_id, provider, clock)
    body = state.calendars[WORK].live()["rich.ics"].body
    for kept in (b"ATTACH", b"meet.example.org", b"CATEGORIES"):
        assert kept in body


def test_b5_a_huge_retry_after_from_a_caldav_server_is_a_wait_like_any_other() -> None:
    """M10b-B-5: the ruling on R14-5 (Google) holds `Retry-After` to a ceiling; the
    CalDAV client of the next task converts the number first. 30 digits are an
    `OverflowError`, 5,000 a `ValueError`: neither is a `SyncError`, so a request
    (connect, the remote calendars, disconnect) answers 500 and a round fails as
    `calendar_sync.error` instead of waiting."""
    import pytest

    from app.modules.calendars.sync.caldav.client import LONGEST_WAIT, Answer, check
    from app.modules.calendars.sync.provider import Throttled

    for digits in (30, 5000):
        answer = Answer(503, b"", "https://dav.test/", None, None, "9" * digits)
        with pytest.raises(Throttled) as waited:
            check(answer)
        assert waited.value.retry_after == LONGEST_WAIT


def test_b5_deeply_nested_json_from_google_is_an_invalid_answer() -> None:
    """M10b-B-5: 8 MiB of `[` is a `RecursionError` in `json.loads`, not a
    `ValueError`; it leaves the client as it is."""
    import pytest

    from app.modules.calendars.sync.google.client import INVALID, _json
    from app.modules.calendars.sync.provider import Unavailable

    with pytest.raises(Unavailable) as refused:
        _json(b"[" * 200_000, 200)
    assert refused.value.code == INVALID
