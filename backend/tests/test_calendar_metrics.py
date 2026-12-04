"""The calendar's metrics (plan M10 task 21): each counts in its place, and labels carry
outcomes, kinds, codes, states and providers only, never content.

The plan's names and the ones the code exports (kept where an earlier task built and
documented them, `PLAN_NAMES`); metrics counted in earlier tasks keep their tests there:
reminders `test_calendar_due_loop.py`, subscription fetches `test_calendar_fetch_loop.py`,
free/busy `test_freebusy.py`, windows `test_event_window.py`, the sync's event kinds
(ignored hrefs among them) `test_calendar_sync_loop.py` and `test_caldav_sync.py`."""

import uuid
from datetime import timedelta
from typing import Any

import pytest
from httpx import AsyncClient
from prometheus_client import generate_latest
from sqlalchemy import update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.metrics import REGISTRY
from app.core.models_base import utcnow
from app.modules.calendars import feed_auth, metrics
from app.modules.calendars.gauges import calendar_gauges, update_calendar_gauges
from app.modules.calendars.reminder_models import CalendarEventReminder
from app.modules.calendars.sync.models import (
    AccountState,
    CalendarAccount,
    CalendarLink,
    LinkStatus,
)
from app.modules.calendars.sync.provider import Unavailable
from app.worker import due
from app.worker.calendar_sync import CalendarSync
from scripts.check_alert_metrics import exported_names
from tests.factories import MakeUser
from tests.factories_calendar import logged_in, new_calendar
from tests.factories_calendar_sync import change, clock, draft, fake, linked, make, masters
from tests.factories_feeds import feeds_on, fetch, new_feed
from tests.factories_ical import ics, import_ics, vevent
from tests.factories_spaces import MakeSpace
from tests.real_db import RealDb
from tests.support.clock import SettableClock
from tests.support.fake_calendar_provider import FakeCalendarProvider, retitled

__all__ = ["clock", "fake"]  # fixtures

LABELS = {"outcome", "kind", "code", "state", "provider"}
# The plan's name → the name the code exports (counters with their `_total`).
PLAN_NAMES = {
    "herd_calendar_sync_runs_total": "herd_calendar_sync_rounds_total",
    "herd_calendar_sync_lag_seconds": "herd_calendar_sync_lag_seconds",
    "herd_calendar_accounts": "herd_calendar_accounts",
    "herd_calendar_links_too_large": "herd_calendar_links_too_large",
    "herd_calendar_sync_conflicts_total": "herd_calendar_sync_events_total",  # conflict_kept
    "herd_calendar_sync_ignored_hrefs_total": "herd_calendar_sync_events_total",  # href_*
    "herd_calendar_reminders_total": "herd_calendar_reminders_total",
    "herd_calendar_reminder_lag_seconds": "herd_calendar_reminder_lag_seconds",
    "herd_calendar_subscription_fetches_total": "herd_calendar_subscription_fetches_total",
    "herd_calendar_feed_requests_total": "herd_calendar_feed_requests_total",
    "herd_calendar_freebusy_limited_total": "herd_calendar_freebusy_limited_total",
    "herd_calendar_import_skipped_total": "herd_calendar_import_skipped_total",
    "herd_calendar_windows_too_dense_total": "herd_calendar_window_too_dense_total",
}


def _value(name: str, **labels: str) -> float:
    return REGISTRY.get_sample_value(name, labels) or 0.0


def test_every_planned_metric_is_exported_with_bounded_labels() -> None:
    exported = exported_names()
    for planned, name in PLAN_NAMES.items():
        assert name in exported, planned
    calendar_gauges()
    for collector in list(REGISTRY._names_to_collectors.values()):  # noqa: SLF001
        name = getattr(collector, "_name", "")
        if name.startswith("herd_calendar_"):
            assert set(getattr(collector, "_labelnames", ())) <= LABELS, name


async def test_sync_rounds_count_by_provider_and_outcome(
    real_db: RealDb, fake: FakeCalendarProvider, clock: SettableClock
) -> None:
    at = await linked(real_db, fake, clock)
    fake.add(at.remote, draft("Planung"))
    before = _value("herd_calendar_sync_rounds_total", provider="caldav", outcome="synced")
    loop = CalendarSync(real_db.database, providers={"caldav": fake}, clock=clock)
    await loop.round()
    after = _value("herd_calendar_sync_rounds_total", provider="caldav", outcome="synced")
    assert after == before + 1
    assert [e.title for e in await masters(real_db, at.calendar_id)] == ["Planung"]


async def test_a_failed_round_logs_its_ids_and_code_only(
    real_db: RealDb,
    fake: FakeCalendarProvider,
    clock: SettableClock,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Review R21-6: each failed round logs one line, the account's id, the outcome and
    the code (`HerdCalendarSyncFailing` points there)."""
    at = await linked(real_db, fake, clock)
    fake.fail("changes", Unavailable("calendar_sync.timeout"))
    with caplog.at_level("INFO"):
        await CalendarSync(real_db.database, providers={"caldav": fake}, clock=clock).round()
    [line] = [r for r in caplog.records if r.getMessage() == "calendar.sync_round_failed"]
    shown = {k: getattr(line, k) for k in ("account_id", "outcome", "code")}
    assert shown == {
        "account_id": str(at.account_id),
        "outcome": "failed",
        "code": "calendar_sync.timeout",
    }


async def test_a_kept_conflict_is_counted_without_its_content(
    real_db: RealDb, fake: FakeCalendarProvider, clock: SettableClock
) -> None:
    at = await linked(real_db, fake, clock)
    rid = fake.add(at.remote, draft("Alt"))
    loop = CalendarSync(real_db.database, providers={"caldav": fake}, clock=clock)
    await loop.round()
    [event] = await masters(real_db, at.calendar_id)
    await change(real_db, event.id, title="Vertraulich hier")
    fake.edit(at.remote, rid, retitled(fake.live(at.remote)[rid], "Vertraulich dort"))
    before = _value("herd_calendar_sync_events_total", kind="conflict_kept")
    clock.advance(timedelta(minutes=10))
    await loop.round()
    assert _value("herd_calendar_sync_events_total", kind="conflict_kept") == before + 1
    text = generate_latest(REGISTRY).decode()
    assert "Vertraulich" not in text


async def test_the_gauges_read_accounts_links_and_what_waits(
    real_db: RealDb, fake: FakeCalendarProvider, clock: SettableClock
) -> None:
    first = await linked(real_db, fake, clock)
    second = await linked(real_db, fake, clock, email=real_db.owner_email)
    now = clock.now()
    made = await make(
        real_db,
        first,
        "Geheim",
        starts_at=now + timedelta(days=1),
        ends_at=now + timedelta(days=1, hours=1),
    )
    async with real_db.database.session_factory() as session, session.begin():
        await session.execute(
            update(CalendarAccount)
            .where(CalendarAccount.id == first.account_id)
            .values(next_sync_at=now - timedelta(minutes=20))
        )
        await session.execute(
            update(CalendarAccount)
            .where(CalendarAccount.id == second.account_id)
            .values(state=AccountState.NEEDS_RECONNECT)
        )
        await session.execute(
            update(CalendarLink)
            .where(CalendarLink.id == second.link_id)
            .values(state=LinkStatus.TOO_LARGE)
        )
        await session.execute(
            update(CalendarEventReminder)
            .where(CalendarEventReminder.event_id == made)
            .values(next_at=now - timedelta(minutes=7))
        )
    async with real_db.database.session_factory() as session:
        await update_calendar_gauges(session, now)
    assert _value("herd_calendar_accounts", provider="caldav", state="active") == 1
    assert _value("herd_calendar_accounts", provider="caldav", state="needs_reconnect") == 1
    assert _value("herd_calendar_accounts", provider="caldav", state="failing") == 0
    assert _value("herd_calendar_accounts", provider="caldav", state="paused") == 0
    assert _value("herd_calendar_accounts", provider="google", state="active") == 0
    assert _value("herd_calendar_links_too_large") == 1
    assert _value("herd_calendar_sync_lag_seconds") == 20 * 60
    assert _value("herd_calendar_reminder_lag_seconds") == 7 * 60

    # A claimed account (its lease running) and a reminder set aside wait for nobody.
    async with real_db.database.session_factory() as session, session.begin():
        await session.execute(
            update(CalendarAccount)
            .where(CalendarAccount.id == first.account_id)
            .values(leased_until=now + timedelta(minutes=5))
        )
        await session.execute(
            update(CalendarEventReminder)
            .where(CalendarEventReminder.event_id == made)
            .values(next_at=now + timedelta(minutes=1))
        )
    async with real_db.database.session_factory() as session:
        await update_calendar_gauges(session, now)
    assert _value("herd_calendar_sync_lag_seconds") == 0
    assert _value("herd_calendar_reminder_lag_seconds") == 0


async def test_the_due_loop_reads_the_calendar_gauges(
    real_db: RealDb, monkeypatch: pytest.MonkeyPatch
) -> None:
    seen: list[object] = []

    async def noted(session: AsyncSession, now: object) -> None:
        seen.append(now)

    monkeypatch.setattr(due, "update_calendar_gauges", noted)
    loop = due.DueLoop(real_db.database, clock=SettableClock(utcnow()))
    await loop.update_metrics()
    assert seen == [loop.clock.now()]


async def test_in_maintenance_nothing_of_the_calendar_counts_as_late(
    real_db: RealDb, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Review R21-8: the calendar's loops wait in maintenance on purpose, so the lag
    gauges read 0 (their alerts stay quiet) and the database is not asked."""
    asked: list[object] = []

    async def noted(session: AsyncSession, now: object) -> None:
        asked.append(now)

    monkeypatch.setattr(due, "update_calendar_gauges", noted)
    gauges = calendar_gauges()
    gauges.sync_lag.set(1200)
    gauges.reminder_lag.set(420)
    loop = due.DueLoop(real_db.database, clock=SettableClock(utcnow()), paused=lambda: True)
    await loop.update_metrics()
    assert asked == []
    assert _value("herd_calendar_sync_lag_seconds") == 0
    assert _value("herd_calendar_reminder_lag_seconds") == 0


async def test_feed_requests_count_by_outcome(
    owner: AsyncClient,
    member_client: AsyncClient,
    client: AsyncClient,
    secret_key: None,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    await feeds_on(owner)
    plain, busy = await new_feed(member_client), await new_feed(member_client, busy_only=True)

    def counts() -> dict[str, float]:
        outcomes = ("served", "denied", "limited", "unavailable")
        return {o: _value("herd_calendar_feed_requests_total", outcome=o) for o in outcomes}

    before = counts()
    assert (await fetch(client, plain["id"], plain["secret"])).status_code == 200
    assert (await fetch(client, plain["id"], "herd_cal_wrong")).status_code == 401
    monkeypatch.setattr(feed_auth, "FETCH_LIMIT", 1)
    assert (await fetch(client, plain["id"], plain["secret"])).status_code == 429
    monkeypatch.setattr(feed_auth, "FETCH_LIMIT", 30)
    monkeypatch.setattr(get_settings(), "secret_key", None)
    assert (await fetch(client, busy["id"], busy["secret"])).status_code == 503
    after = counts()
    assert {o: after[o] - before[o] for o in after} == {
        "served": 1,
        "denied": 1,
        "limited": 1,
        "unavailable": 1,
    }


async def test_import_counts_what_it_skipped_by_code(
    make_client: Any, make_user: MakeUser, make_space: MakeSpace
) -> None:
    moderator = await make_user()
    space = await make_space("team", members=[(moderator, "moderator")])
    client = await logged_in(make_client, moderator)
    calendar = await new_calendar(client, space.id, "Team")
    code = "ical.rrule_unsupported"
    before = _value("herd_calendar_import_skipped_total", code=code)
    data = ics(
        vevent(f"{uuid.uuid4()}@example.com", "SUMMARY:Eins"),
        vevent(f"{uuid.uuid4()}@example.com", "SUMMARY:Sekunde", "RRULE:FREQ=SECONDLY"),
    )
    result = await import_ics(client, calendar["id"], data)
    assert result["skipped"] == {code: 1}
    assert _value("herd_calendar_import_skipped_total", code=code) == before + 1


async def test_an_unknown_skip_code_counts_as_other(session: AsyncSession) -> None:
    """Review R21-4: the label set is the import's codes and `other`, never a string
    as the reader's child process sent it."""
    from app.core.db import run_after_commit  # noqa: PLC0415

    name = "herd_calendar_import_skipped_total"
    before = _value(name, code="other"), _value(name, code="ical.text_cut")
    metrics.count_skipped(session, {"ical.made_up": 2, "ical.text_cut": 1})
    await run_after_commit(session)
    assert _value(name, code="other") == before[0] + 2
    assert _value(name, code="ical.text_cut") == before[1] + 1
