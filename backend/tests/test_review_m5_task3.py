"""Proofs of the fresh review of plan M5 rest, task 3 (state per file, loop, operation).
Each test fails at d6c9be1 and should pass once its finding is fixed.

- RA3-1: a text whose full-text vector PostgreSQL refuses (`search_tsv`, a generated
  column: "string is too long for tsvector") can never be written `done`; the write's
  error leaves the row `queued`, so it is claimed again after every lease, forever,
  always first in the queue.
- RA3-3: `HERD_CONVERT_CPU_SECONDS` may be 300, the child's wall time twice that, but
  the lease is 5 minutes and `held` refuses an expired one: a file that uses its CPU
  time up is never written `conversion.too_costly` and is converted again forever.
"""

from datetime import timedelta
from pathlib import Path

import pytest
from httpx import AsyncClient

from app.core.config import get_settings
from app.core.models_base import utcnow
from app.modules.conversion.bounded import TooCostly
from app.modules.conversion.registry import Markdown
from app.modules.wiki.conversion_models import AttachmentConversion, ConversionState
from app.worker import conversion
from app.worker.conversion import LEASE, ConversionLoop
from tests.factories import login
from tests.factories_conversion import conversion_of, team_page, uploaded
from tests.real_db import MakeRealClient, RealDb
from tests.support.clock import SettableClock


@pytest.fixture
def clock() -> SettableClock:
    return SettableClock(utcnow() + timedelta(hours=1))


async def _owner(real_db: RealDb, make_real_client: MakeRealClient) -> AsyncClient:
    owner = await make_real_client(csrf=True)
    await login(owner, real_db.owner_email)
    return owner


async def _row(real_db: RealDb, attachment_id: str) -> AttachmentConversion | None:
    async with real_db.database.session_factory() as session:
        return await conversion_of(session, attachment_id)


def dense_words() -> bytes:
    """Under 200,000 characters (about 400 KiB) of distinct two-letter words, an umlaut
    and an ideograph each: the German stem and the simple form differ, so the vector
    holds two lexemes a word and passes PostgreSQL's 1 MiB."""
    ideographs = [chr(c) for c in range(0x4E00, 0x9FA6)] + [chr(c) for c in range(0x3400, 0x4DB6)]
    words = [umlaut + sign for umlaut in "äöü" for sign in ideographs][:66_000]
    return " ".join(words).encode()


async def test_ra3_1_a_text_the_search_vector_refuses_does_not_stay_queued_for_ever(
    real_db: RealDb, make_real_client: MakeRealClient, clock: SettableClock
) -> None:
    owner = await _owner(real_db, make_real_client)
    body = await uploaded(owner, await team_page(owner), "woerter.txt", dense_words())
    loop = ConversionLoop(real_db.database, clock=clock, paused=lambda: False)
    for _ in range(3):  # three leases: every one converts it again and fails to write
        try:
            await loop.round()
        except Exception:  # noqa: BLE001, S110 - today: the write's database error
            pass
        clock.advance(LEASE + timedelta(seconds=1))
    row = await _row(real_db, body["id"])
    assert row is not None
    # Settled one way or the other (done with a vector that fits, or failed by a code):
    # never a row every worker takes again after each lease.
    assert row.state != ConversionState.QUEUED


async def test_ra3_3_a_file_that_uses_its_cpu_time_up_fails_at_the_largest_setting(
    real_db: RealDb,
    make_real_client: MakeRealClient,
    clock: SettableClock,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("HERD_CONVERT_CPU_SECONDS", "300")
    get_settings.cache_clear()
    owner = await _owner(real_db, make_real_client)
    body = await uploaded(owner, await team_page(owner), "teuer.txt", b"Hallo\n")
    asked: list[int] = []

    async def burns_its_cpu_time(path: Path, mime: str, *, cpu_seconds: int) -> Markdown:
        asked.append(cpu_seconds)
        clock.advance(timedelta(seconds=cpu_seconds))  # killed by RLIMIT_CPU at the earliest
        raise TooCostly

    monkeypatch.setattr(conversion, "convert_bounded", burns_its_cpu_time)
    loop = ConversionLoop(real_db.database, clock=clock, paused=lambda: False)
    try:
        await loop.round()
        row = await _row(real_db, body["id"])
        assert asked == [300]
        assert row is not None
        assert (row.state, row.error_code) == (ConversionState.FAILED, "conversion.too_costly")
    finally:
        get_settings.cache_clear()
