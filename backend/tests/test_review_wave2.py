"""Proofs of the wave-2 review of the final package (Tasks 3 and 6); each fails now and
should pass after its fix (report `.superpowers/sdd/final/review-wave2.md`)."""

from datetime import timedelta
from pathlib import Path

import pytest
from httpx import AsyncClient

from app.core.config import get_settings
from app.demo import service
from tests.factories import CSRF
from tests.factories_demo import DemoBench, demo_bench
from tests.factories_skills import Lab
from tests.support.clock import SettableClock

__all__ = ["demo_bench"]


async def test_rw2_1_switched_off_a_broken_body_is_not_found_too(
    owner: AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    """RW2-1: decision 9 and S3 say the routes answer 404 `backup.not_found`; the
    body is judged before the guard, so a body without the password answers 422 and
    names the field, switch off or not, owner or not."""
    monkeypatch.setattr(get_settings(), "demo_enabled", False)
    response = await owner.post("/api/admin/demo", json={}, headers=CSRF)
    assert response.status_code == 404, response.text
    assert response.json()["error"]["code"] == "backup.not_found"


async def test_rw2_2_without_ai_a_bad_cursor_is_still_an_unknown_skill(lab: Lab) -> None:
    """RW2-2: the library's list reads its cursor before the gate; `GET /api/skills`
    gates first. Without `ai.use` every skill route answers 404 `skill.not_found`."""
    listed = await lab.gast.get("/api/skills", params={"cursor": "!!!"})
    assert listed.status_code == 404
    response = await lab.gast.get("/api/skill-library", params={"cursor": "!!!"})
    assert response.status_code == 404, response.text
    assert response.json()["error"]["code"] == "skill.not_found"


async def test_rw2_3_a_load_still_at_work_is_not_called_interrupted(
    demo_bench: DemoBench, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """RW2-3: `STALE` (60 min from `started_at`, since the fix) lies beyond the wait for
    the backup before the load (`BACKUP_WAIT_SECONDS`, 15 min) and the build: a load
    whose task is alive in this very process still reads `running` there."""
    monkeypatch.setattr(get_settings(), "backup_dir", tmp_path)
    answer = await demo_bench.load()
    assert answer.status_code == 202, answer.text
    started = (await demo_bench.owner.get("/api/admin/demo")).json()["load"]
    assert started["state"] == "running"
    runner = demo_bench.app.state.demo
    clock = SettableClock(service.CLOCK.now() + timedelta(minutes=59))
    monkeypatch.setattr(service, "CLOCK", clock)
    assert runner.busy  # the task waits for its backup (or would be building)
    load = (await demo_bench.owner.get("/api/admin/demo")).json()["load"]
    assert load["state"] == "running", load
