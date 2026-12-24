"""The worker's conversion loop (plan M5 rest, decisions 6 and 7, task 3), on savepoints
of the test's connection at a settable clock, against the local storage: what each
outcome writes, the backoff of a failing storage, maintenance, and no pooled
connection held while the child converts (on the committed database)."""

import asyncio
import uuid
from collections.abc import AsyncIterator
from datetime import timedelta
from pathlib import Path
from typing import Any

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.models_base import utcnow
from app.core.storage import StorageUnavailable
from app.modules.conversion.bounded import Busy, TooCostly
from app.modules.conversion.lanes import Lane
from app.modules.conversion.registry import Markdown
from app.modules.wiki import conversion_metrics, conversion_outcome
from app.modules.wiki.conversion_models import ConversionState
from app.modules.wiki.conversion_repository import ToConvert
from app.worker import conversion
from app.worker.conversion import ConversionLoop
from tests.factories import login
from tests.factories_conversion import conversion_of, team_page, uploaded
from tests.factories_mail_loop import Beside
from tests.factories_wiki import Wiki, new_page
from tests.real_db import MakeRealClient, RealDb
from tests.support.clock import SettableClock


class Counted:
    def __init__(self, monkeypatch: pytest.MonkeyPatch) -> None:
        self.outcomes: list[str] = []
        original = conversion_metrics.converted

        def converted(outcome: str) -> None:
            original(outcome)
            self.outcomes.append(outcome)

        monkeypatch.setattr(conversion_metrics, "converted", converted)


@pytest.fixture
def counted(monkeypatch: pytest.MonkeyPatch) -> Counted:
    return Counted(monkeypatch)


@pytest.fixture(autouse=True)
def one_at_a_time(monkeypatch: pytest.MonkeyPatch) -> None:
    """Savepoints of one connection take one conversion at a time."""
    monkeypatch.setattr(conversion, "AT_ONCE", 1)


@pytest.fixture
def clock() -> SettableClock:
    # An hour ahead: an upload made after this, on a slow machine too, is due to it.
    return SettableClock(utcnow() + timedelta(hours=1))


def _loop(session: AsyncSession, clock: SettableClock, **kw: Any) -> ConversionLoop:
    return ConversionLoop(Beside(session), clock=clock, paused=lambda: False, **kw)  # type: ignore[arg-type]


async def _file(wiki: Wiki, name: str, data: bytes) -> str:
    page = await new_page(wiki.editor, wiki.space_id, f"Seite {uuid.uuid4().hex[:6]}")
    return str((await uploaded(wiki.editor, page, name, data))["id"])


async def test_a_text_file_turns_done_with_its_markdown(
    wiki: Wiki, session: AsyncSession, clock: SettableClock, counted: Counted
) -> None:
    csv = await _file(wiki, "bericht.csv", b"Name,Preis\nApfel,3\n")
    html = await _file(
        wiki, "seite.html", b"<!doctype html><html><body><h1>Titel</h1><p>Wort</p></body></html>"
    )
    loop = _loop(session, clock)
    assert await loop.round() is True  # as many claimed as it takes: more may be due
    assert await loop.round() is True
    assert await loop.round() is False
    assert sorted(counted.outcomes) == ["done", "done"]
    row = await conversion_of(session, csv)
    assert row is not None and row.state == ConversionState.DONE
    assert row.markdown is not None and "| Name | Preis |" in row.markdown
    assert (row.truncated, row.converted_at, row.version, row.leased_until) == (
        False,
        clock.now(),
        2,
        None,
    )
    page = await conversion_of(session, html)
    assert page is not None and page.markdown is not None
    assert "# Titel" in page.markdown and "Wort" in page.markdown


async def test_a_long_text_is_cut_and_marked(
    wiki: Wiki, session: AsyncSession, clock: SettableClock, counted: Counted
) -> None:
    file = await _file(wiki, "lang.txt", ("Satz. " * 50_000).encode())
    await _loop(session, clock).round()
    row = await conversion_of(session, file)
    assert row is not None and row.state == ConversionState.DONE and row.truncated is True
    assert row.markdown is not None and len(row.markdown) <= 200_000


class Refusing:
    """A storage that fails, or is never to be asked."""

    def __init__(self, error: Exception) -> None:
        self.error = error
        self.opened = 0

    async def open(self, key: str) -> AsyncIterator[bytes]:
        self.opened += 1
        raise self.error


async def test_a_file_over_the_limit_fails_without_opening_the_storage(
    wiki: Wiki,
    session: AsyncSession,
    clock: SettableClock,
    counted: Counted,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    file = await _file(wiki, "gross.txt", b"x" * (70 * 1024))
    monkeypatch.setattr(get_settings(), "convert_max_bytes", 64 * 1024)
    storage = Refusing(AssertionError("asked"))
    await _loop(session, clock, storage=storage).round()
    row = await conversion_of(session, file)
    assert row is not None and (row.state, row.error_code) == (
        ConversionState.FAILED,
        "conversion.too_large",
    )
    assert storage.opened == 0 and row.markdown is None
    assert counted.outcomes == ["too_large"]


async def test_a_file_without_text_fails_empty(
    wiki: Wiki, session: AsyncSession, clock: SettableClock, counted: Counted
) -> None:
    file = await _file(wiki, "leer.html", b"<!doctype html><html><body>  </body></html>")
    await _loop(session, clock).round()
    row = await conversion_of(session, file)
    assert row is not None and row.error_code == "conversion.empty"
    assert counted.outcomes == ["empty"]


async def test_a_child_that_gives_up_fails_too_costly(
    wiki: Wiki,
    session: AsyncSession,
    clock: SettableClock,
    counted: Counted,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    file = await _file(wiki, "a.txt", b"Hallo\n")
    seen: list[tuple[str, int]] = []

    async def costly(path: Path, mime: str, *, cpu_seconds: int) -> Markdown:
        seen.append((mime, cpu_seconds))
        assert path.read_bytes() == b"Hallo\n"  # noqa: ASYNC240 - the spooled copy
        raise TooCostly

    monkeypatch.setattr(conversion, "convert_bounded", costly)
    monkeypatch.setattr(get_settings(), "convert_cpu_seconds", 7)
    await _loop(session, clock).round()
    row = await conversion_of(session, file)
    assert row is not None and row.error_code == "conversion.too_costly"
    assert seen == [("text/plain", 7)]
    assert counted.outcomes == ["too_costly"]
    assert not list((get_settings().data_dir / "tmp").iterdir())  # the spool is gone


async def test_a_failing_storage_is_tried_again_then_fails_unavailable(
    wiki: Wiki, session: AsyncSession, clock: SettableClock, counted: Counted
) -> None:
    file = await _file(wiki, "a.txt", b"Hallo\n")
    storage = Refusing(StorageUnavailable("down"))
    loop = _loop(session, clock, storage=storage)
    waits = []
    for _ in range(4):
        before = clock.now()
        await loop.round()
        row = await conversion_of(session, file)
        assert row is not None and row.state == ConversionState.QUEUED
        waits.append(row.next_attempt_at - before)
        await loop.round()  # not yet due
        clock.set(row.next_attempt_at)
    assert waits == [timedelta(minutes=m) for m in (1, 2, 4, 8)]
    await loop.round()
    row = await conversion_of(session, file)
    assert row is not None and (row.state, row.error_code, row.attempts) == (
        ConversionState.FAILED,
        "conversion.unavailable",
        5,
    )
    assert storage.opened == 5
    assert counted.outcomes == ["retried"] * 4 + ["unavailable"]


async def test_full_child_slots_give_the_lease_back(
    wiki: Wiki,
    session: AsyncSession,
    clock: SettableClock,
    counted: Counted,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    file = await _file(wiki, "a.txt", b"Hallo\n")

    async def busy(path: Path, mime: str, *, cpu_seconds: int) -> Markdown:
        raise Busy

    monkeypatch.setattr(conversion, "convert_bounded", busy)
    await _loop(session, clock).round()
    row = await conversion_of(session, file)
    assert row is not None and row.state == ConversionState.QUEUED
    assert (row.attempts, row.leased_until, row.version) == (0, None, 1)
    assert row.next_attempt_at == clock.now() + timedelta(minutes=1)
    assert counted.outcomes == []


async def test_in_maintenance_nothing_is_claimed_or_written(
    wiki: Wiki,
    session: AsyncSession,
    clock: SettableClock,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    file = await _file(wiki, "a.txt", b"Hallo\n")
    paused = False
    loop = ConversionLoop(Beside(session), clock=clock, paused=lambda: paused)  # type: ignore[arg-type]
    paused = True
    assert await loop.round() is False
    row = await conversion_of(session, file)
    assert row is not None and row.leased_until is None
    paused = False

    async def maintenance_begins(path: Path, mime: str, *, cpu_seconds: int) -> Markdown:
        nonlocal paused
        paused = True
        return Markdown("Hallo", False)

    monkeypatch.setattr(conversion, "convert_bounded", maintenance_begins)
    await loop.round()
    row = await conversion_of(session, file)
    assert row is not None and row.state == ConversionState.QUEUED
    assert row.leased_until is not None  # it runs out; nothing else was written


async def test_no_connection_is_held_while_the_child_runs(
    real_db: RealDb, make_real_client: MakeRealClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    owner = await make_real_client()
    await login(owner, real_db.owner_email)
    body = await uploaded(owner, await team_page(owner), "a.txt", b"Hallo Welt\n")
    pool = real_db.database.engine.pool
    held: list[int] = []
    real = conversion.convert_bounded

    async def watching(path: Path, mime: str, *, cpu_seconds: int) -> Markdown:
        held.append(pool.checkedout())  # type: ignore[attr-defined]
        return await real(path, mime, cpu_seconds=cpu_seconds)

    monkeypatch.setattr(conversion, "convert_bounded", watching)
    loop = ConversionLoop(
        real_db.database, clock=SettableClock(utcnow() + timedelta(seconds=1)), paused=lambda: False
    )
    await loop.round()
    assert held == [0]
    async with real_db.database.session_factory() as session:
        row = await conversion_of(session, body["id"])
        assert row is not None and row.state == ConversionState.DONE
        assert row.markdown == "Hallo Welt"


async def test_an_unexpected_error_is_tried_again_then_fails_error(
    wiki: Wiki,
    session: AsyncSession,
    clock: SettableClock,
    counted: Counted,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Review M5 RA3-1: an error none of the outcomes names is counted against the row
    like a failing storage, so no row is converted for ever."""
    file = await _file(wiki, "a.txt", b"Hallo\n")

    async def broken(path: Path, mime: str, *, cpu_seconds: int) -> Markdown:
        raise RuntimeError("a bug")

    monkeypatch.setattr(conversion, "convert_bounded", broken)
    loop = _loop(session, clock)
    for _ in range(4):
        assert await loop.round() is True
        row = await conversion_of(session, file)
        assert row is not None and row.state == ConversionState.QUEUED
        assert row.leased_until is None
        clock.set(row.next_attempt_at)
    await loop.round()
    row = await conversion_of(session, file)
    assert row is not None and (row.state, row.error_code, row.attempts) == (
        ConversionState.FAILED,
        "conversion.error",
        5,
    )
    assert row.converted_at == clock.now()
    assert counted.outcomes == ["retried"] * 4 + ["error"]
    logged = [r for r in caplog.records if r.getMessage() == "conversion.unexpected"]
    assert [getattr(r, "error", None) for r in logged] == ["RuntimeError"] * 5


async def test_an_error_writing_the_outcome_counts_against_the_row(
    wiki: Wiki,
    session: AsyncSession,
    clock: SettableClock,
    counted: Counted,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    file = await _file(wiki, "a.txt", b"Hallo\n")

    async def refused(*args: object) -> None:
        raise RuntimeError("the write failed")

    monkeypatch.setattr(conversion.conversion_outcome, "done", refused)
    await _loop(session, clock).round()
    row = await conversion_of(session, file)
    assert row is not None and (row.state, row.attempts, row.leased_until) == (
        ConversionState.QUEUED,
        1,
        None,
    )
    assert row.next_attempt_at == clock.now() + timedelta(minutes=1)
    assert counted.outcomes == ["retried"]


async def test_a_failing_row_never_holds_the_others_up(
    wiki: Wiki,
    session: AsyncSession,
    clock: SettableClock,
    counted: Counted,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The row that failed is due later, so the next round takes the next file."""
    bad = await _file(wiki, "kaputt.txt", b"kaputt\n")
    good = await _file(wiki, "gut.txt", b"gut\n")
    real = conversion.convert_bounded

    async def one_breaks(path: Path, mime: str, *, cpu_seconds: int) -> Markdown:
        if path.read_bytes() == b"kaputt\n":  # noqa: ASYNC240 - the spooled copy
            raise RuntimeError("a bug")
        return await real(path, mime, cpu_seconds=cpu_seconds)

    monkeypatch.setattr(conversion, "convert_bounded", one_breaks)
    loop = _loop(session, clock)
    await loop.round()
    await loop.round()
    row = await conversion_of(session, good)
    assert row is not None and row.state == ConversionState.DONE
    failing = await conversion_of(session, bad)
    assert failing is not None and failing.attempts == 1


def test_the_lease_outlasts_the_longest_child(monkeypatch: pytest.MonkeyPatch) -> None:
    """Review M5 RA3-3: never shorter than the child's wall time and a margin."""
    settings = get_settings()
    for cpu in (1, 20, 120, 300):
        monkeypatch.setattr(settings, "convert_cpu_seconds", cpu)
        lease = conversion.lease_for(settings)
        assert lease >= timedelta(seconds=bounded_wall(cpu)) + conversion.LEASE_MARGIN
        assert lease >= conversion.LEASE
    monkeypatch.setattr(settings, "convert_cpu_seconds", 300)
    assert conversion.lease_for(settings) == timedelta(seconds=660)


def bounded_wall(cpu_seconds: int) -> int:
    from app.modules.conversion.bounded import WALL_FACTOR

    return WALL_FACTOR * cpu_seconds


async def test_a_claim_leases_for_the_settings_lease(
    wiki: Wiki,
    session: AsyncSession,
    clock: SettableClock,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    file = await _file(wiki, "a.txt", b"Hallo\n")
    monkeypatch.setattr(get_settings(), "convert_cpu_seconds", 250)
    leases = []

    async def slow(path: Path, mime: str, *, cpu_seconds: int) -> Markdown:
        row = await conversion_of(session, file)
        assert row is not None
        leases.append(row.leased_until)
        return Markdown("Hallo", False)

    monkeypatch.setattr(conversion, "convert_bounded", slow)
    await _loop(session, clock).round()
    assert leases == [clock.now() + timedelta(seconds=560)]


def test_one_child_at_a_time_by_default() -> None:
    """Review M5 RA3-4: the worker's memory holds the worker and one child at
    HERD_CONVERT_MAX_BYTES (docs/KONFIGURATION.md): one row a round, one child slot."""
    from app.modules.conversion import bounded

    assert conversion.AT_ONCE == 1
    assert bounded.SLOTS == 1


@pytest.mark.parametrize("lane", list(Lane))
async def test_the_attempt_is_counted_before_the_file_is_read(
    wiki: Wiki, session: AsyncSession, clock: SettableClock, lane: Lane
) -> None:
    """Review RA8-7: a file that takes the process down leaves its attempt counted."""
    file = await _file(wiki, "a.txt", b"Hallo\n")
    row = await conversion_of(session, file)
    assert row is not None
    row.lane = lane.value
    row.leased_until = until = clock.now() + timedelta(minutes=5)
    await session.flush()
    found = await conversion_outcome.begun(
        session, row.attachment_id, until, row.version, clock.now()
    )
    assert isinstance(found, ToConvert)
    assert (row.attempts, row.version, row.leased_until) == (1, 1, until)
    row.attempts = conversion_outcome.MAX_ATTEMPTS
    given_up = await conversion_outcome.begun(
        session, row.attachment_id, until, row.version, clock.now()
    )
    assert isinstance(given_up, conversion_outcome.GivenUp)
    assert (row.state, row.error_code) == (ConversionState.FAILED, "conversion.error")


async def test_a_file_begun_five_times_is_given_up_and_counted_once(
    wiki: Wiki, session: AsyncSession, clock: SettableClock, counted: Counted
) -> None:
    file = await _file(wiki, "a.txt", b"Hallo\n")
    row = await conversion_of(session, file)
    assert row is not None
    row.attempts = 5
    await session.flush()
    storage = Refusing(AssertionError("asked"))
    await _loop(session, clock, storage=storage).round()
    row = await conversion_of(session, file)
    assert row is not None and (row.state, row.error_code) == (
        ConversionState.FAILED,
        "conversion.error",
    )
    assert storage.opened == 0 and counted.outcomes == ["error"]


async def test_an_orderly_stop_gives_the_file_and_its_attempt_back(
    wiki: Wiki,
    session: AsyncSession,
    clock: SettableClock,
    counted: Counted,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Review RA8-7: five deployments in the middle of a long file must not fail it."""
    file = await _file(wiki, "a.txt", b"Hallo\n")
    begun, stop = asyncio.Event(), asyncio.Event()

    async def long(path: Path, mime: str, *, cpu_seconds: int) -> Markdown:
        begun.set()
        await asyncio.Event().wait()
        raise AssertionError("not reached")

    monkeypatch.setattr(conversion, "convert_bounded", long)
    serving = asyncio.create_task(_loop(session, clock).serve(stop))
    await asyncio.wait_for(begun.wait(), timeout=10)
    row = await conversion_of(session, file)
    assert row is not None and row.attempts == 1
    stop.set()
    await asyncio.wait_for(serving, timeout=10)
    row = await conversion_of(session, file)
    assert row is not None and row.state == ConversionState.QUEUED
    assert (row.attempts, row.leased_until, row.next_attempt_at) == (0, None, clock.now())
    assert counted.outcomes == []
