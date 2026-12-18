"""Races at a conversion's row (plan M5 rest, review focus 3, task 3) on the committed
database: an attachment or its page deleted while its file converts, „Neu umwandeln“
while an old lease still runs, two loops at once and a worker that outlived its lease.
Exactly one result or none: never a text at a deleted row, never a newer result
overwritten."""

import asyncio
import uuid
from datetime import timedelta
from pathlib import Path
from typing import Any

import pytest
from httpx import AsyncClient
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.actor import Actor
from app.core.models_base import utcnow
from app.modules.conversion.bounded import TooCostly
from app.modules.conversion.registry import Markdown
from app.modules.users.models import User
from app.modules.wiki.conversion_models import AttachmentConversion, ConversionState
from app.modules.wiki.conversions import ConversionService
from app.worker import conversion
from app.worker.conversion import LEASE, ConversionLoop
from tests.factories import login
from tests.factories_calendar import actor_of
from tests.factories_conversion import conversion_of, team_page, uploaded
from tests.real_db import MakeRealClient, RealDb
from tests.support.clock import SettableClock


def _loop(real_db: RealDb, clock: SettableClock) -> ConversionLoop:
    return ConversionLoop(real_db.database, clock=clock, paused=lambda: False)


async def _owner(real_db: RealDb, make_real_client: MakeRealClient) -> AsyncClient:
    owner = await make_real_client(csrf=True)
    await login(owner, real_db.owner_email)
    return owner


async def _row(real_db: RealDb, attachment_id: str) -> AttachmentConversion | None:
    async with real_db.database.session_factory() as session:
        return await conversion_of(session, attachment_id)


@pytest.fixture
def clock() -> SettableClock:
    # An hour ahead: an upload made after this, on a slow machine too, is due to it.
    return SettableClock(utcnow() + timedelta(hours=1))


@pytest.mark.parametrize("what", ["attachment", "page"])
async def test_a_deletion_while_converting_writes_nothing(
    what: str,
    real_db: RealDb,
    make_real_client: MakeRealClient,
    clock: SettableClock,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    owner = await _owner(real_db, make_real_client)
    page = await team_page(owner)
    body = await uploaded(owner, page, "a.txt", b"Hallo\n")

    async def deleted_meanwhile(path: Path, mime: str, *, cpu_seconds: int) -> Markdown:
        if what == "attachment":
            r = await owner.delete(f"/api/attachments/{body['id']}")
            assert r.status_code == 204, r.text
        else:
            fresh = (await owner.get(f"/api/pages/{page['id']}")).json()
            r = await owner.post(
                f"/api/pages/{page['id']}/trash", json={"version": fresh["version"]}
            )
            assert r.status_code == 204, r.text
            r = await owner.delete(f"/api/pages/{page['id']}")
            assert r.status_code == 204, r.text
        return Markdown("Hallo", False)

    monkeypatch.setattr(conversion, "convert_bounded", deleted_meanwhile)
    await _loop(real_db, clock).round()  # no error
    assert await _row(real_db, body["id"]) is None  # gone with it; no text written


async def test_queued_again_meanwhile_the_old_result_is_dropped(
    real_db: RealDb,
    make_real_client: MakeRealClient,
    clock: SettableClock,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    owner = await _owner(real_db, make_real_client)
    body = await uploaded(owner, await team_page(owner), "a.txt", b"Hallo\n")
    attachment_id = uuid.UUID(body["id"])
    stalled = asyncio.Event()
    go_on = asyncio.Event()

    async def slow(path: Path, mime: str, *, cpu_seconds: int) -> Markdown:
        stalled.set()
        await go_on.wait()
        return Markdown("alt", False)

    async def costly(path: Path, mime: str, *, cpu_seconds: int) -> Markdown:
        raise TooCostly

    monkeypatch.setattr(conversion, "convert_bounded", slow)
    old = asyncio.create_task(_loop(real_db, clock).round())
    await stalled.wait()
    # The old worker outlives its lease; another takes the row and fails it.
    clock.advance(LEASE + timedelta(seconds=1))
    monkeypatch.setattr(conversion, "convert_bounded", costly)
    await _loop(real_db, clock).round()
    row = await _row(real_db, body["id"])
    assert row is not None and row.state == ConversionState.FAILED
    # „Neu umwandeln“ queues it again, then the old worker finishes.
    async with real_db.database.session_factory() as session, session.begin():
        await ConversionService(session, clock=clock).retry(
            await _owner_actor(session, real_db), attachment_id, row.version
        )
    go_on.set()
    await old
    row = await _row(real_db, body["id"])
    assert row is not None
    assert (row.state, row.markdown, row.leased_until) == (ConversionState.QUEUED, None, None)


async def _owner_actor(session: AsyncSession, real_db: RealDb) -> Actor:
    user = await session.scalar(select(User).where(User.email == real_db.owner_email))
    assert user is not None
    return await actor_of(session, user)


async def test_an_expired_lease_writes_nothing(
    real_db: RealDb,
    make_real_client: MakeRealClient,
    clock: SettableClock,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    owner = await _owner(real_db, make_real_client)
    body = await uploaded(owner, await team_page(owner), "a.txt", b"Hallo\n")

    async def outlived(path: Path, mime: str, *, cpu_seconds: int) -> Markdown:
        clock.advance(LEASE + timedelta(seconds=1))
        return Markdown("spät", False)

    monkeypatch.setattr(conversion, "convert_bounded", outlived)
    await _loop(real_db, clock).round()
    row = await _row(real_db, body["id"])
    assert row is not None and row.state == ConversionState.QUEUED
    assert row.markdown is None and row.version == 1
    # Due to the next claim: the lease ran out.
    monkeypatch.setattr(
        conversion, "convert_bounded", lambda *a, **k: _ready(Markdown("Hallo", False))
    )
    await _loop(real_db, clock).round()
    row = await _row(real_db, body["id"])
    assert row is not None and (row.state, row.markdown) == (ConversionState.DONE, "Hallo")


async def _ready(markdown: Markdown) -> Markdown:
    return markdown


async def test_two_loops_never_take_the_same_row(
    real_db: RealDb,
    make_real_client: MakeRealClient,
    clock: SettableClock,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    owner = await _owner(real_db, make_real_client)
    page = await team_page(owner)
    ids = [
        (await uploaded(owner, page, f"d{n}.txt", f"Datei {n}\n".encode()))["id"] for n in range(5)
    ]
    converted: list[bytes] = []

    async def noting(path: Path, mime: str, *, cpu_seconds: int) -> Markdown:
        # Not the child: four at once would find the process's two slots full.
        data = path.read_bytes()  # noqa: ASYNC240 - a test's small file
        converted.append(data)
        await asyncio.sleep(0)
        return Markdown(data.decode().strip(), False)

    monkeypatch.setattr(conversion, "convert_bounded", noting)
    first, second = _loop(real_db, clock), _loop(real_db, clock)
    for _ in range(3):
        await asyncio.gather(first.round(), second.round())
    assert sorted(converted) == sorted(f"Datei {n}\n".encode() for n in range(5))
    for attachment_id in ids:
        row = await _row(real_db, attachment_id)
        assert row is not None and row.state == ConversionState.DONE and row.version == 2


async def test_a_row_changed_since_the_claim_is_not_read(
    real_db: RealDb,
    make_real_client: MakeRealClient,
    clock: SettableClock,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    owner = await _owner(real_db, make_real_client)
    body = await uploaded(owner, await team_page(owner), "a.txt", b"Hallo\n")
    seen: list[str] = []

    async def never(path: Path, mime: str, *, cpu_seconds: int) -> Markdown:
        seen.append(mime)
        return Markdown("x", False)

    loop = _loop(real_db, clock)
    real_one = loop.one

    async def changed_first(attachment_id: uuid.UUID, until: Any, version: int) -> str | None:
        async with real_db.database.session_factory() as session, session.begin():
            await session.execute(
                update(AttachmentConversion)
                .where(AttachmentConversion.attachment_id == attachment_id)
                .values(version=AttachmentConversion.version + 1, leased_until=None)
            )
        return await real_one(attachment_id, until, version)

    monkeypatch.setattr(conversion, "convert_bounded", never)
    monkeypatch.setattr(loop, "one", changed_first)
    await loop.round()
    assert seen == []
    row = await _row(real_db, body["id"])
    assert row is not None and row.state == ConversionState.QUEUED and row.markdown is None
