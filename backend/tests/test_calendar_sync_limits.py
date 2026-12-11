"""What bounds one linked account's round (review of M10 task 13b, R13b-2 and R13b-3):
pages per round, a time limit per provider call, items the database refuses, overlong
ids and tokens, the import's write gate."""

import asyncio
from contextlib import asynccontextmanager
from datetime import datetime, timedelta

import pytest

from app.modules.calendars import import_gate
from app.modules.calendars.import_gate import ImportBusy
from app.modules.calendars.sync import context, pull
from app.modules.calendars.sync.provider import Access, Changes, LinkState
from tests.factories_calendar_sync import (
    account_of,
    clock,
    draft,
    event_links,
    fake,
    link_of,
    linked,
    masters,
    sync,
)
from tests.real_db import RealDb
from tests.support.clock import SettableClock
from tests.support.fake_calendar_provider import FakeCalendarProvider

__all__ = ["clock", "fake"]  # fixtures


class Endless(FakeCalendarProvider):
    """A read whose pages never end (the clock stands still)."""

    def __init__(self) -> None:
        super().__init__()
        self.asked: list[str | None] = []

    async def changes(self, access: Access, link: LinkState, page: str | None) -> Changes:
        self.asked.append(page)
        return Changes([], next_page=str(int(page or 0) + 1))


async def test_a_round_reads_at_most_its_pages_and_the_next_goes_on_there(
    real_db: RealDb, fake: FakeCalendarProvider, clock: SettableClock
) -> None:
    endless = Endless()
    at = await linked(real_db, endless, clock)
    result = await sync(real_db, endless, at, clock)
    assert result.outcome == "synced"
    assert len(endless.asked) == pull.PAGES_PER_ROUND
    assert (await link_of(real_db, at.link_id)).sync_page == str(pull.PAGES_PER_ROUND)
    assert (await account_of(real_db, at.account_id)).next_sync_at == clock.now()  # at once
    assert "put" not in endless.calls  # nothing sent while its read goes on
    await sync(real_db, endless, at, clock)
    assert endless.asked[pull.PAGES_PER_ROUND] == str(pull.PAGES_PER_ROUND)


async def test_a_full_read_over_several_rounds_deletes_only_what_it_did_not_meet(
    real_db: RealDb,
    fake: FakeCalendarProvider,
    clock: SettableClock,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    at = await linked(real_db, fake, clock)
    fake.page_size = 2
    ids = [fake.add(at.remote, draft(f"T{n}", datetime(2026, 11, 23 + n, 10))) for n in range(5)]
    await sync(real_db, fake, at, clock)
    assert len(await masters(real_db, at.calendar_id)) == 5
    fake.remove(at.remote, ids[3])
    fake.expire(at.remote)
    monkeypatch.setattr(pull, "PAGES_PER_ROUND", 1)
    for _ in range(4):
        await sync(real_db, fake, at, clock)
    assert sorted(e.title for e in await masters(real_db, at.calendar_id)) == [
        "T0",
        "T1",
        "T2",
        "T4",
    ]
    assert (await link_of(real_db, at.link_id)).sync_page is None


async def test_a_provider_call_that_hangs_is_a_failure_with_a_code(
    real_db: RealDb,
    fake: FakeCalendarProvider,
    clock: SettableClock,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(context, "PROVIDER_CALL_SECONDS", 0.05)
    at = await linked(real_db, fake, clock)

    async def hang(_name: str) -> None:
        await asyncio.sleep(5)

    fake.before_call = hang
    assert (await sync(real_db, fake, at, clock)).outcome == "failed"
    assert (await account_of(real_db, at.account_id)).last_code == context.TIMEOUT


async def test_an_overlong_token_ends_the_read_as_a_failure(
    real_db: RealDb, fake: FakeCalendarProvider, clock: SettableClock
) -> None:
    class LongToken(FakeCalendarProvider):
        async def changes(self, access: Access, link: LinkState, page: str | None) -> Changes:
            return Changes([], next_token="t" * 5000)

    provider = LongToken()
    at = await linked(real_db, provider, clock)
    assert (await sync(real_db, provider, at, clock)).outcome == "failed"
    assert (await account_of(real_db, at.account_id)).last_code == pull.TOKEN_TOO_LONG
    assert (await link_of(real_db, at.link_id)).sync_token is None


async def test_an_overlong_remote_id_is_skipped_and_the_rest_is_read(
    real_db: RealDb, fake: FakeCalendarProvider, clock: SettableClock
) -> None:
    at = await linked(real_db, fake, clock)
    fake.add(at.remote, draft("Lang"), remote_id="r" * 2000)
    fake.add(at.remote, draft("Gut"))
    result = await sync(real_db, fake, at, clock)
    assert result.outcome == "synced"
    assert result.counts[pull.TOO_LONG] == 1
    assert [e.title for e in await masters(real_db, at.calendar_id)] == ["Gut"]


async def test_two_remote_objects_with_one_uid_keep_the_first(
    real_db: RealDb, fake: FakeCalendarProvider, clock: SettableClock
) -> None:
    at = await linked(real_db, fake, clock)
    first = fake.add(at.remote, draft("Eins", uid="same@remote.example.com"))
    fake.add(at.remote, draft("Zwei", uid="same@remote.example.com"))
    result = await sync(real_db, fake, at, clock)
    assert result.counts["skipped_uid_taken"] == 1
    assert [e.title for e in await masters(real_db, at.calendar_id)] == ["Eins"]
    assert [link.remote_id for link in await event_links(real_db, at.link_id)] == [first]


async def test_an_item_the_database_refuses_is_skipped_and_the_page_goes_on(
    real_db: RealDb,
    fake: FakeCalendarProvider,
    clock: SettableClock,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from sqlalchemy.exc import IntegrityError

    at = await linked(real_db, fake, clock)
    fake.add(at.remote, draft("Kaputt"))
    fake.add(at.remote, draft("Gut"))
    applied = pull.apply_item

    async def refusing(r, session, actor, link, item):  # type: ignore[no-untyped-def]
        if item.draft is not None and item.draft.content.title == "Kaputt":
            await applied(r, session, actor, link, item)
            raise IntegrityError("insert", {}, Exception("refused"))
        await applied(r, session, actor, link, item)

    monkeypatch.setattr(pull, "apply_item", refusing)
    result = await sync(real_db, fake, at, clock)
    assert result.outcome == "synced"
    assert result.counts[pull.REJECTED] == 1
    assert [e.title for e in await masters(real_db, at.calendar_id)] == ["Gut"]  # rolled back
    assert (await link_of(real_db, at.link_id)).sync_token is not None


async def test_a_busy_import_gate_waits_a_minute_and_is_no_failure(
    real_db: RealDb,
    fake: FakeCalendarProvider,
    clock: SettableClock,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    class Full:
        @asynccontextmanager
        async def slot(self):  # type: ignore[no-untyped-def]
            raise ImportBusy()
            yield

    monkeypatch.setattr(import_gate, "writing", lambda: Full())
    at = await linked(real_db, fake, clock)
    fake.add(at.remote, draft("Dort"))
    assert (await sync(real_db, fake, at, clock)).outcome == "busy"
    row = await account_of(real_db, at.account_id)
    assert (row.failures, row.next_sync_at) == (0, clock.now() + timedelta(minutes=1))
    assert await masters(real_db, at.calendar_id) == []


async def test_a_passing_database_error_fails_the_page_and_the_next_round_reads_it(
    real_db: RealDb,
    fake: FakeCalendarProvider,
    clock: SettableClock,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Re-check RC13b-4: a deadlock is no refusal of the item; its token stays."""
    from sqlalchemy.exc import OperationalError

    at = await linked(real_db, fake, clock)
    fake.add(at.remote, draft("Eins"))
    fake.add(at.remote, draft("Zwei"))
    applied = pull.apply_item
    raised: list[str] = []

    async def deadlocked(r, session, actor, link, item):  # type: ignore[no-untyped-def]
        if not raised and item.draft is not None and item.draft.content.title == "Zwei":
            raised.append(item.remote_id)
            raise OperationalError("update", {}, Exception("deadlock detected"))
        await applied(r, session, actor, link, item)

    monkeypatch.setattr(pull, "apply_item", deadlocked)
    assert (await sync(real_db, fake, at, clock)).outcome == "failed"
    assert raised
    assert await masters(real_db, at.calendar_id) == []  # the whole page went back
    assert (await link_of(real_db, at.link_id)).sync_token is None
    assert (await sync(real_db, fake, at, clock)).outcome == "synced"
    assert sorted(e.title for e in await masters(real_db, at.calendar_id)) == ["Eins", "Zwei"]
