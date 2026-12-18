"""Two loads of the demo at once start one (plan Schlusspaket Task 3, review focus 5):
a double click in one process (the runner's claim) and two API processes (the row's
unique index), each on real commits."""

import asyncio
from typing import Any

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import func, select

from app.demo import runner
from app.demo.models import DemoLoad
from app.web.public import create_public_app
from tests.factories import PASSWORD, login
from tests.factories_demo import PEOPLE_PASSWORD, DemoBench, demo_bench

__all__ = ["demo_bench"]
BODY = {"people_password": PEOPLE_PASSWORD}


async def _rows(bench: DemoBench) -> int:
    async with bench.db.database.session_factory() as session:
        return int(await session.scalar(select(func.count()).select_from(DemoLoad)) or 0)


def _codes(answers: list[Any]) -> list[str]:
    return sorted(
        "202" if a.status_code == 202 else f"{a.status_code} {a.json()['error']['code']}"
        for a in answers
    )


@pytest.fixture(autouse=True)
def short_wait(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(runner, "WAIT_SECONDS", 0.2)  # no worker: the winner fails soon


async def test_a_double_click_starts_one(demo_bench: DemoBench) -> None:
    answers = await asyncio.gather(
        demo_bench.owner.post("/api/admin/demo", json=BODY),
        demo_bench.owner.post("/api/admin/demo", json=BODY),
    )
    assert _codes(list(answers)) == ["202", "409 demo.running"]
    assert await _rows(demo_bench) == 1
    await demo_bench.wait()


async def test_two_loads_at_once_start_one(demo_bench: DemoBench) -> None:
    other_app = create_public_app()  # a second API process with its own runner
    other = AsyncClient(
        transport=ASGITransport(app=other_app, raise_app_exceptions=False),
        base_url="http://test",
        headers={"X-Requested-With": "herd"},
    )
    try:
        await login(other, demo_bench.db.owner_email, PASSWORD)
        answers = await asyncio.gather(
            demo_bench.owner.post("/api/admin/demo", json=BODY),
            other.post("/api/admin/demo", json=BODY),
        )
        assert _codes(list(answers)) == ["202", "409 demo.running"]
        assert await _rows(demo_bench) == 1
        await demo_bench.wait()
    finally:
        await other_app.state.demo.stop()
        await other.aclose()
