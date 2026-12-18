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
    data_dir: Path,
) -> None:
    monkeypatch.setenv("HERD_CONVERT_CPU_SECONDS", "300")
    # Fresh settings forget the fixture's directory: name it again, never `/data`.
    monkeypatch.setenv("HERD_DATA_DIR", str(data_dir))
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


# RA3-4: the loop runs `AT_ONCE` children beside the worker, inside the worker's
# container. The chart limits that container to 384 MiB; a worker idles at 173 MiB
# (docs/STECKBRIEF.md, „Worker-Speicher“), and one child converting an HTML file of the
# default `HERD_CONVERT_MAX_BYTES` that is one long paragraph takes about 150 MiB. Two
# such uploads converted at once pass the limit: the container is killed (the worker is
# its largest process), their leases run out, and the same two files are taken together
# again.
WORKER_IDLE_MIB = 173

_PEAK = (
    "import resource, subprocess, sys;"
    "done = subprocess.run([sys.executable, '-E', '-s', '-m', 'app.modules.conversion.child',"
    " '20', str(1 << 30), '200000', 'text/html', sys.argv[1]],"
    " stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL);"
    "print(done.returncode, resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss // 1024)"
)


def _mib(quantity: str) -> int:
    assert quantity.endswith("Mi"), quantity
    return int(quantity[:-2])


def test_ra3_4_two_conversions_fit_the_charts_worker_beside_the_worker(tmp_path: Path) -> None:
    import subprocess
    import sys

    import yaml

    from app.core.config_convert import ConvertSettings
    from app.modules.conversion.bounded import _ROOT
    from tests.support.conversion_hostile import html_one_line

    limit = ConvertSettings.model_fields["convert_max_bytes"].default
    file = tmp_path / "absatz.html"
    file.write_bytes(html_one_line(limit))  # an ordinary shape: one long paragraph
    out = subprocess.run(  # noqa: S603 - our own child, as `convert_bounded` starts it
        [sys.executable, "-c", _PEAK, str(file)],
        capture_output=True,
        text=True,
        cwd=_ROOT,
        check=True,
    ).stdout.split()
    assert out[0] == "0"  # it converts; nothing fails here
    child_mib = int(out[1])
    values = yaml.safe_load(
        (_ROOT.parent / "deploy/helm/to-herd-cats-ai/values.yaml").read_text(encoding="utf-8")
    )
    worker_limit = _mib(values["worker"]["resources"]["limits"]["memory"])
    assert WORKER_IDLE_MIB + conversion.AT_ONCE * child_mib <= worker_limit, (
        f"{WORKER_IDLE_MIB} MiB idle + {conversion.AT_ONCE} children of {child_mib} MiB "
        f"> the chart's {worker_limit} MiB"
    )
