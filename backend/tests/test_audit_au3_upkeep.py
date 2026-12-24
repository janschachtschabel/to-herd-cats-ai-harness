"""Audit AU3-8 and AU3-1 (rows): each expiring table has its turn whatever the others
did, and no batch begins once maintenance did."""

import logging
import secrets
from datetime import datetime, timedelta
from typing import Any

import pytest
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.models_base import utcnow
from app.core.ratelimit import RateLimitHit
from app.core.retention import upkeep_after
from app.modules.auth.models import UserSession
from app.modules.backups.repository import BackupRunRepository
from app.modules.users.models import User
from app.worker import upkeep
from tests.real_db import RealDb

HITS = "rate_limit_hit"


async def _old_rows(real_db: RealDb, now: datetime) -> None:
    async with real_db.database.session_factory() as session, session.begin():
        owner = await session.scalar(select(User).where(User.email == real_db.owner_email))
        assert owner is not None
        ended = now - upkeep_after("user_session") - timedelta(minutes=1)
        session.add_all(
            UserSession(
                org_id=owner.org_id,
                user_id=owner.id,
                token_hash=secrets.token_hex(32),
                expires_at=ended,
            )
            for _ in range(3)
        )
        session.add(RateLimitHit(key="test:old", hit_at=now - timedelta(minutes=11)))


async def _left(real_db: RealDb) -> tuple[int, int]:
    async with real_db.database.session_factory() as session:
        sessions = await session.scalar(select(func.count()).select_from(UserSession))
        hits = await session.scalar(select(func.count()).select_from(RateLimitHit))
    return int(sessions or 0), int(hits or 0)


@pytest.mark.parametrize("failing", [HITS, "user_session"])
async def test_au3_8_a_failing_table_stops_no_other(
    real_db: RealDb,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
    failing: str,
) -> None:
    now = utcnow()
    await _old_rows(real_db, now)
    ran: list[str] = []
    original = upkeep.remove_expired

    async def remove(session: AsyncSession, table: str, *args: Any) -> int:
        if table == failing:
            raise RuntimeError("this table cannot be cleaned")
        return await original(session, table, *args)

    async def interrupt(self: BackupRunRepository, at: datetime) -> None:
        ran.append("dead_backups")

    monkeypatch.setattr(upkeep, "remove_expired", remove)
    monkeypatch.setattr(BackupRunRepository, "interrupt_dead", interrupt)
    with caplog.at_level(logging.WARNING), pytest.raises(RuntimeError):
        await upkeep.run_upkeep(real_db.database, wall=now, now=now, limit=2)
    assert await _left(real_db) == ((0, 1) if failing == HITS else (3, 0))
    assert ran == ["dead_backups"]
    failed = [r for r in caplog.records if r.getMessage() == "due.cleanup_part_failed"]
    assert [getattr(r, "part", None) for r in failed] == [failing]


async def test_au3_1_no_batch_of_rows_begins_in_maintenance(
    real_db: RealDb, monkeypatch: pytest.MonkeyPatch
) -> None:
    now = utcnow()
    await _old_rows(real_db, now)
    maintenance = False
    original = upkeep.remove_expired

    async def remove(session: AsyncSession, table: str, *args: Any) -> int:
        nonlocal maintenance
        removed = await original(session, table, *args)
        maintenance = maintenance or removed > 0  # begins during the first batch
        return removed

    monkeypatch.setattr(upkeep, "remove_expired", remove)
    removed = await upkeep.run_upkeep(
        real_db.database, wall=now, now=now, limit=1, paused=lambda: maintenance
    )
    assert removed == 1
