"""An owner's load of the demo (plan Schlusspaket decisions 2, 3, 7, 8): a task in the
API process that took the request, at most one per process (the claim, taken before
the request writes its row; across processes the row's unique index decides), after
that request committed. Not a queued job: the people's password lives in this task's
memory alone (S1) and goes as a hash onto their three accounts.

The task (1) waits for the backup requested before it (`BACKUP_WAIT`, else
`demo.backup_failed`) and keeps its archive; (2) opens a session of the owner's own
(device „Demo-Daten“), which it ends in `finally`; (3) builds `UI_PARTS` through the
public API of this very app (`httpx.ASGITransport`: the same rights, checks, audits
and events as a browser), noting each part as the row's `step`; (4) makes two agents
without a run where a model is assigned to everyone (`idle_agents.py`), else
`agents = skipped`; (5) ends `done`, or `failed` with a code only: `demo.worker_missing`
(the worker's system entries did not come within `WAIT_SECONDS`), `demo.exists`,
`demo.backup_failed`, `demo.step_failed` (never the API's answer). What was made stays.
Every change tells the owners (`backup.changed`). When the process stops the task is
cancelled and the row stays `running`, which reads as `interrupted` later. Every write
of the task is fenced (review RW2-3): only while the row is still `running` since this
load began (`DemoRepository.change`); once another load took it over, the task stops
and writes nothing more (`_Lost`)."""

import asyncio
import logging
import uuid
from collections.abc import AsyncIterator, Callable
from contextlib import asynccontextmanager, suppress
from dataclasses import dataclass, field
from datetime import datetime

import httpx
from starlette.requests import HTTPConnection
from starlette.types import ASGIApp

from app.core.clock import SYSTEM_CLOCK, Clock
from app.core.config import get_settings
from app.core.db import Database, get_database
from app.core.security import hash_token
from app.demo import idle_agents
from app.demo.api import DemoFailed, WorkerMissing
from app.demo.build import Connect, DemoExists, seed
from app.demo.models import DemoAgents, DemoState
from app.demo.repository import DemoRepository
from app.modules.audit.recorder import record_system
from app.modules.auth.cookies import session_cookie_name
from app.modules.auth.service import AuthService
from app.modules.backups.live import tell_managers
from app.modules.backups.models import BackupState
from app.modules.backups.repository import BackupRunRepository
from app.modules.users.models import User

logger = logging.getLogger(__name__)

CLOCK: Clock = SYSTEM_CLOCK  # tests set one of their own
UI_PARTS = frozenset({"pages", "messaging", "tickets", "sprints", "calendar"})
WAIT_SECONDS = 60.0  # for the worker's system entries
BACKUP_WAIT_SECONDS = 15 * 60.0
BACKUP_POLL_SECONDS = 1.0
DEVICE = "Demo-Daten"
BASE_URL = "https://demo-data"  # https: the session cookie is a secure one
# A connection as the task's clients make them, for the session cookie's name.
_CONNECTION = HTTPConnection(
    {"type": "http", "scheme": "https", "server": ("demo-data", 443), "path": "/", "headers": []}
)


class DemoBusy(Exception):  # noqa: N818 (a verdict)
    """A load runs or is being started in this process."""


class _Lost(Exception):  # noqa: N818 (a verdict)
    """The row is no longer this load's: another load took it over."""


class _Failed(Exception):
    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code


@dataclass(frozen=True, slots=True)
class _Job:
    org_id: uuid.UUID
    load_id: uuid.UUID
    started_at: datetime
    owner_id: uuid.UUID
    password: str = field(repr=False)
    backup_id: uuid.UUID | None


class DemoRunner:
    """At most one load per process, from the claim on (as `backups/replacing.py`)."""

    def __init__(self, app_of: Callable[[], ASGIApp]) -> None:
        self._app_of = app_of
        self._claimed = False
        self._tasks: set[asyncio.Task[None]] = set()

    @property
    def busy(self) -> bool:
        return self._claimed or any(not task.done() for task in self._tasks)

    def claim(self) -> "Claim":
        if self.busy:
            raise DemoBusy()
        self._claimed = True
        return Claim(self)

    async def stop(self) -> None:
        """Cancel every load under way (the process stops) and wait for each."""
        tasks = [task for task in self._tasks if not task.done()]
        for task in tasks:
            task.cancel()
        for task in tasks:
            with suppress(asyncio.CancelledError):
                await task

    def _launch(self, job: _Job) -> None:
        task = asyncio.create_task(self._run(job))
        self._tasks.add(task)
        task.add_done_callback(self._tasks.discard)

    async def _run(self, job: _Job) -> None:
        progress = _Progress(get_database(), job)
        token: str | None = None
        try:
            if job.backup_id is not None:
                await progress.note(archive=await _backup(progress.db, job.backup_id))
            await progress.step("people")
            token = await _open_session(progress.db, job.owner_id)
            async with _clients(self._app_of(), token) as (admin, connect):
                seeded = await seed(
                    connect,
                    admin=admin,
                    people_password=job.password,
                    settle=_nothing,
                    wait_seconds=WAIT_SECONDS,
                    parts=UI_PARTS,
                    on_part=progress.step,
                )
                await progress.step("agents")
                made = await idle_agents.build(
                    admin, space_id=seeded.space_id, responsible_id=seeded.ids["anna"]
                )
            await progress.done(DemoAgents.MADE if made else DemoAgents.SKIPPED, len(seeded.ids))
        except _Lost:
            logger.warning("demo.load_superseded")
        except _Failed as failed:
            await progress.failed(failed.code)
        except WorkerMissing:
            await progress.failed("demo.worker_missing")
        except DemoExists:
            await progress.failed("demo.exists")
        except DemoFailed:
            await progress.failed("demo.step_failed")
        except Exception as exc:
            logger.warning("demo.load_broke", extra={"error": type(exc).__name__})
            await progress.failed("demo.step_failed")
        finally:
            if token is not None:
                with suppress(Exception):
                    await _end_session(progress.db, token)


class Claim:
    """A runner taken by one request: `start` it, or `release` it if the request ends
    without a load. Either happens once."""

    def __init__(self, runner: DemoRunner) -> None:
        self._runner: DemoRunner | None = runner

    def start(
        self,
        org_id: uuid.UUID,
        load_id: uuid.UUID,
        started_at: datetime,
        owner_id: uuid.UUID,
        people_password: str,
        backup_id: uuid.UUID | None = None,
    ) -> None:
        runner = self._take()
        job = _Job(org_id, load_id, started_at, owner_id, people_password, backup_id)
        runner._launch(job)  # noqa: SLF001

    def release(self) -> None:
        if self._runner is not None:
            self._take()

    def _take(self) -> DemoRunner:
        runner, self._runner = self._runner, None
        if runner is None:
            raise RuntimeError("claim used twice")
        runner._claimed = False  # noqa: SLF001 (its own claim)
        return runner


class _Progress:
    """The row's changes, each in a transaction of its own that tells the owners."""

    def __init__(self, db: Database, job: _Job) -> None:
        self.db = db
        self.job = job
        self.at = "backup" if job.backup_id else "people"

    async def step(self, step: str) -> None:
        self.at = step
        await self.note(step=step)

    async def note(self, **values: object) -> None:
        job = self.job
        async with self.db.session_factory() as session, session.begin():
            repo = DemoRepository(session)
            if not await repo.change(job.org_id, job.load_id, job.started_at, **values):
                raise _Lost()
            await tell_managers(session, job.org_id, None)

    async def done(self, agents: DemoAgents, people: int) -> None:
        details: dict[str, object] = {"people": people, "agents": str(agents)}
        await self._end(DemoState.DONE, None, "demo.loaded", details, agents=agents)

    async def failed(self, code: str) -> None:
        logger.warning("demo.load_failed", extra={"code": code, "step": self.at})
        details: dict[str, object] = {"step": self.at, "code": code}
        await self._end(DemoState.FAILED, code, "demo.load_failed", details)

    async def _end(
        self,
        state: DemoState,
        code: str | None,
        action: str,
        details: dict[str, object],
        **values: object,
    ) -> None:
        job = self.job
        async with self.db.session_factory() as session, session.begin():
            repo = DemoRepository(session)
            at = CLOCK.now()
            ended = {"state": state, "finished_at": at, "error_code": code, **values}
            if not await repo.change(job.org_id, job.load_id, job.started_at, **ended):
                logger.warning("demo.load_superseded")
                return
            await record_system(session, job.org_id, action, "demo_load", job.load_id, details)
            await tell_managers(session, job.org_id, None)


async def _nothing() -> None:
    """The running worker writes the system entries itself."""


async def _backup(db: Database, backup_id: uuid.UUID) -> str:
    """The archive of the backup before the load, once the worker made it."""
    for _ in range(int(BACKUP_WAIT_SECONDS / BACKUP_POLL_SECONDS) + 1):
        async with db.session_factory() as session:
            run = await BackupRunRepository(session).get(backup_id)
        if run is None or run.state in (BackupState.FAILED, BackupState.INTERRUPTED):
            raise _Failed("demo.backup_failed")
        if run.state == BackupState.OK and run.archive:
            return run.archive
        await asyncio.sleep(BACKUP_POLL_SECONDS)
    raise _Failed("demo.backup_failed")


async def _open_session(db: Database, owner_id: uuid.UUID) -> str:
    """A session of the owner's own for the task: its token stays in this task."""
    async with db.session_factory() as session, session.begin():
        owner = await session.get(User, owner_id)
        if owner is None or not owner.is_active:
            raise _Failed("demo.step_failed")
        auth = AuthService(session, get_settings())
        token = await auth.open_session(owner)
        await auth.sessions.note_device(hash_token(token), DEVICE)
    return token


async def _end_session(db: Database, token: str) -> None:
    async with db.session_factory() as session, session.begin():
        await AuthService(session, get_settings()).logout(token)


@asynccontextmanager
async def _clients(app: ASGIApp, token: str) -> AsyncIterator[tuple[httpx.AsyncClient, Connect]]:
    """The owner's client (her task's session) and `connect` for the people's; all
    closed at the end."""
    opened: list[httpx.AsyncClient] = []
    transport = httpx.ASGITransport(app=app, client=("127.0.0.1", 0))

    def make(cookie: str | None = None) -> httpx.AsyncClient:
        headers = {"X-Requested-With": "herd", "User-Agent": "to-herd-cats-ai demo"}
        if cookie is not None:
            headers["Cookie"] = cookie
        client = httpx.AsyncClient(transport=transport, base_url=BASE_URL, headers=headers)
        opened.append(client)
        return client

    async def connect() -> httpx.AsyncClient:
        return make()

    name = session_cookie_name(_CONNECTION, get_settings())
    try:
        yield make(f"{name}={token}"), connect
    finally:
        for client in opened:
            with suppress(Exception):
                await client.aclose()
