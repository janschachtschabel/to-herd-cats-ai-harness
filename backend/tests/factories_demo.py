"""Fixtures of the demo's load (plan Schlusspaket Task 3).

- `installation`: the tests' first installation as the bootstrap leaves it (the owner
  with her personal space, „Allgemein“ with `#allgemein`), on the test session.
- `demo_bench` (`real_db`): a fresh installation (the member `real_db` makes removed),
  the owner signed in, a worker dispatching the outbox in
  this process, the public app's own `DemoRunner`; `wait(client)` until the load ends.
"""

import asyncio
import uuid
from collections.abc import AsyncIterator
from contextlib import suppress
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pytest
from fastapi import FastAPI
from httpx import AsyncClient
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

import app.worker.handlers  # noqa: F401 (registers every handler, as the worker does)
from app.core.config import get_settings
from app.demo import runner as demo_runner
from app.modules.messaging.channels import ChannelService
from app.modules.orgs.models import Organization
from app.modules.spaces.models import Space
from app.modules.spaces.service import SpaceService
from app.modules.users.models import User
from app.worker.dispatcher import Dispatcher
from tests.factories import PASSWORD, login
from tests.real_db import MakeRealClient, RealDb

__all__ = ["DemoBench", "Installation", "demo_bench", "installation", "worker"]

PEOPLE_PASSWORD = "Kranich-Moewe-Faehre-71"  # no context word, not a common one


@dataclass
class Installation:
    org: Organization
    owner: User
    general: Space
    channel_id: uuid.UUID


@pytest.fixture
async def installation(session: AsyncSession, org: Organization, owner_user: User) -> Installation:
    general = await SpaceService(session).create_general(org.id)
    assert general is not None
    channel = await ChannelService(session).create_general(org.id, general.id)
    return Installation(org, owner_user, general, channel.id)


async def _dispatching(bench_db: RealDb, stop: asyncio.Event) -> None:
    dispatcher = Dispatcher(bench_db.database, paused=lambda: False)
    while not stop.is_set():
        if not await dispatcher.dispatch_batch():
            with suppress(TimeoutError):
                await asyncio.wait_for(stop.wait(), 0.05)


@dataclass
class DemoBench:
    db: RealDb
    app: FastAPI
    owner: AsyncClient
    make: MakeRealClient

    async def wait(self, seconds: float = 120) -> dict[str, Any]:
        """The load's state once it is no longer `running` (the page's view)."""
        for _ in range(int(seconds / 0.1)):
            response = await self.owner.get("/api/admin/demo")
            assert response.status_code == 200, response.text
            load: dict[str, Any] = response.json()["load"]
            if load is not None and load["state"] != "running":
                return load
            await asyncio.sleep(0.1)
        raise AssertionError("the demo's load did not end")

    async def load(self, **body: Any) -> Any:
        return await self.owner.post(
            "/api/admin/demo", json={"people_password": PEOPLE_PASSWORD, **body}
        )


async def _alone(bench_db: RealDb) -> None:
    """A fresh installation holds its first owner alone (review RW2-6): the member
    `real_db` makes goes, with her personal space."""
    async with bench_db.database.session_factory() as session, session.begin():
        member = await session.scalar(select(User).where(User.email == bench_db.member_email))
        assert member is not None
        await session.execute(delete(Space).where(Space.owner_user_id == member.id))
        await session.delete(member)


@pytest.fixture
async def worker(real_db: RealDb) -> AsyncIterator[None]:
    """A worker dispatching the outbox in this process while the test runs."""
    stop = asyncio.Event()
    task = asyncio.create_task(_dispatching(real_db, stop))
    yield
    stop.set()
    await task


# A backup directory this machine has not (review RM-3: never None, a `Path`).
NO_BACKUP_DIR = Path("/nonexistent/herd-backups")


@pytest.fixture
async def demo_bench(
    real_db: RealDb,
    real_app: FastAPI,
    make_real_client: MakeRealClient,
    monkeypatch: pytest.MonkeyPatch,
) -> AsyncIterator[DemoBench]:
    """The bench without a worker (ask for `worker` too for one) and without a backup
    directory there (a test sets `backup_dir` for one; review RM-3: a directory that is
    not there is no place for a backup)."""
    monkeypatch.setattr(get_settings(), "backup_dir", NO_BACKUP_DIR)
    await _alone(real_db)
    owner = await make_real_client()
    await login(owner, real_db.owner_email, PASSWORD)
    runner: demo_runner.DemoRunner = real_app.state.demo
    try:
        yield DemoBench(real_db, real_app, owner, make_real_client)
    finally:
        await runner.stop()
