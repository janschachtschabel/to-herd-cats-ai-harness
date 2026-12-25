"""The worker's copies in Google Drive (plan backup nach Google Drive, task 5): what is
copied when, going on after a broken line, clearing, giving up and telling, and a copy
brought back."""

import asyncio
import hashlib
from datetime import timedelta
from typing import Any

import pytest
from pydantic import SecretStr
from sqlalchemy import select, update

from app.core import secrets
from app.core.config import get_settings
from app.modules.ai.secret_rotation import rotate_secrets
from app.modules.backup_drive import fetching
from app.modules.backup_drive.models import BackupDrive
from app.modules.messaging.notification_models import Notification
from app.ops import sealing
from app.ops.archive import verify_archive
from app.worker.backup_drive import BackupDriveLoop
from tests.factories_backup_drive import (
    DRIVE,
    Bench,
    _copies_stub,
    _oauth_stub,
    bench,
    copies_google,
    copies_stub,
    oauth_stub,
    public_url,
)
from tests.support.google_upload_stub import UNIT, Stored

__all__ = [
    "_copies_stub",
    "_oauth_stub",
    "bench",
    "copies_google",
    "copies_stub",
    "oauth_stub",
    "public_url",
]


async def _key(bench: Bench) -> str:
    key: str = (await bench.owner.post(f"{DRIVE}/key")).json()["key"]
    return key


def _opened(copy: Stored, key: str) -> bytes:
    opener = sealing.Opener(sealing.parse_key(key))
    return opener.feed(copy.content) + opener.finish()


async def _told(bench: Bench) -> int:
    async with bench.db.database.session_factory() as session:
        rows = await session.scalars(
            select(Notification).where(Notification.reason == "backup_drive")
        )
        return len(rows.all())


async def test_the_newest_backup_is_copied_encrypted(bench: Bench) -> None:
    await bench.connect()
    await bench.archive(1)
    name = await bench.archive(2)
    (bench.directory / "herd-20261116T000000Z-0.1.0.tar").write_bytes(b"no sidecar")
    assert await bench.work()

    [copy] = bench.google.state.copies()
    assert copy.name == f"{name}.enc"
    plain = (bench.directory / name).read_bytes()
    assert plain[:4096] not in copy.content
    assert _opened(copy, await _key(bench)) == plain
    assert len([k for k in bench.google.state.kinds() if k == "put"]) >= 3  # in pieces
    now = await bench.copying()
    assert (now["archive"], now["copied_bytes"]) == (name, len(copy.content))
    assert (now["doing"], now["failures"], now["last_code"]) == (None, 0, None)

    await bench.work()  # nothing new
    assert len(bench.google.state.copies()) == 1
    await bench.archive(3)
    await bench.work()
    assert len(bench.google.state.copies()) == 2


async def test_an_upload_goes_on_where_the_line_broke(bench: Bench) -> None:
    await bench.connect()
    name = await bench.archive(1)
    script = bench.google.state.script["put"]
    script += [(503, "lost"), (503, "backendError"), (429, "rateLimitExceeded")]
    await bench.work()
    [copy] = bench.google.state.copies()
    assert _opened(copy, await _key(bench)) == (bench.directory / name).read_bytes()
    assert bench.waited and (await bench.copying())["failures"] == 0


async def test_a_copy_there_already_is_not_sent_again(bench: Bench) -> None:
    await bench.connect()
    await bench.archive(1)
    await bench.work()
    r = await bench.owner.post(f"{DRIVE}/copy")
    assert r.status_code == 202, r.text
    await bench.work()
    assert bench.google.state.kinds().count("begin") == 1
    bench.google.state.files.clear()  # deleted in Drive by hand, the folder too
    await bench.owner.post(f"{DRIVE}/copy")
    await bench.work()
    assert len(bench.google.state.copies()) == 1


async def test_a_copy_that_arrived_damaged_goes_and_is_tried_again(bench: Bench) -> None:
    await bench.connect()
    await bench.archive(1)
    bench.google.state.corrupt = True
    await bench.work()
    assert bench.google.state.copies() == []
    failed = await bench.copying()
    assert (failed["last_code"], failed["failures"]) == ("backup_drive.checksum", 1)
    assert failed["copied_at"] is None
    bench.google.state.corrupt = False
    await bench.work()
    assert (await bench.copying())["last_code"] is None


async def test_old_copies_go_but_never_anothers(bench: Bench) -> None:
    await bench.connect()
    version = (await bench.copying())["version"]
    await bench.owner.put(f"{DRIVE}/settings", json={"keep": 2, "version": version})
    names = []
    for hour in range(1, 4):
        names.append(await bench.archive(hour))
        await bench.work()
        if hour == 1:
            [first] = bench.google.state.copies()
            other = Stored(
                "other", "x.tar.enc", first.mime, {**first.marks, "key": "0" * 16}, first.parents
            )
            bench.google.state.files["other"] = other
    left = {copy.name for copy in bench.google.state.copies()}
    assert left == {"x.tar.enc", f"{names[1]}.enc", f"{names[2]}.enc"}


async def test_a_failing_clearing_does_not_fail_the_copy(bench: Bench) -> None:
    await bench.connect()
    version = (await bench.copying())["version"]
    await bench.owner.put(f"{DRIVE}/settings", json={"keep": 1, "version": version})
    await bench.archive(1)
    await bench.work()
    await bench.archive(2)
    bench.google.state.script["delete"].append((500, "backendError"))
    await bench.work()
    assert len(bench.google.state.copies()) == 2
    assert (await bench.copying())["failures"] == 0


async def test_a_full_drive_deletes_nothing_and_tells_at_the_fifth(bench: Bench) -> None:
    await bench.connect()
    await bench.archive(1)
    await bench.work()
    await bench.archive(2)
    waits = []
    for attempt in range(1, 7):
        bench.google.state.script["begin"].append((403, "storageQuotaExceeded"))
        await bench.work()
        failed = await bench.row()
        assert (failed.last_code, failed.failures) == ("backup_drive.drive_full", attempt)
        waits.append(failed.next_at - bench.clock.now())
        assert await _told(bench) == (1 if attempt >= 5 else 0)
    assert waits[:3] == [timedelta(minutes=m) for m in (5, 10, 20)]
    assert len(bench.google.state.copies()) == 1
    await bench.work()
    assert (await bench.row()).failures == 0


async def test_a_refused_access_waits_for_an_owner(bench: Bench) -> None:
    await bench.connect()
    await bench.archive(1)
    bench.google.state.script["list"] += [(401, "authError")] * 2  # renewed once, refused again
    await bench.work()
    refused = await bench.copying()
    assert refused["state"] == "needs_reconnect"
    assert refused["last_code"] == "google.not_authorized"
    assert await _told(bench) == 1
    assert not await bench.work()
    r = await bench.owner.post(f"{DRIVE}/copy")
    assert r.json()["error"]["code"] == "backup_drive.not_connected"
    assert await bench.consent() == "connected"
    await bench.work()
    assert len(bench.google.state.copies()) == 1


async def test_letting_go_in_the_middle_ends_the_copy(bench: Bench) -> None:
    await bench.connect()
    await bench.archive(1)

    async def gone() -> None:
        async with bench.db.database.session_factory() as session, session.begin():
            await session.execute(update(BackupDrive).values(connector_id=None))

    running = asyncio.get_running_loop()
    bench.google.state.on["begin"] = lambda: asyncio.run_coroutine_threadsafe(
        gone(), running
    ).result(5)
    await bench.work()
    assert bench.google.state.copies() == []
    assert (await bench.row()).copied_at is None


async def test_maintenance_writes_nothing(bench: Bench) -> None:
    await bench.connect()
    await bench.archive(1)
    paused = [False]
    bench.google.state.on["begin"] = lambda: paused.__setitem__(0, True)
    loop = BackupDriveLoop(bench.db.database, clock=bench.clock, paused=lambda: paused[0])
    bench.clock.advance(timedelta(hours=1))
    await loop.round()
    assert bench.google.state.copies() == []
    assert not await loop.round()


async def test_a_stopping_worker_gives_the_copy_back(bench: Bench) -> None:
    await bench.connect()
    await bench.archive(1)
    entered = asyncio.Event()
    running = asyncio.get_running_loop()
    bench.google.state.on["begin"] = lambda: running.call_soon_threadsafe(entered.set)
    bench.google.state.script["put"] += [(503, "backendError")] * 50
    stop = asyncio.Event()
    bench.clock.advance(timedelta(hours=1))
    serving = asyncio.create_task(bench.loop.serve(stop))
    await asyncio.wait_for(entered.wait(), 20)
    stop.set()
    await asyncio.wait_for(serving, 20)
    row = await bench.row()
    assert (row.leased_until, row.doing) == (None, None)


async def _fetch(bench: Bench, body: dict[str, Any]) -> tuple[int, dict[str, Any]]:
    r = await bench.owner.post(f"{DRIVE}/fetch", json=body)
    return r.status_code, r.json()


async def test_a_copy_comes_back_as_an_archive(bench: Bench) -> None:
    await bench.connect()
    name = await bench.archive(1)
    await bench.work()
    plain = (bench.directory / name).read_bytes()
    [listed] = (await bench.owner.get(f"{DRIVE}/copies")).json()["items"]
    assert (listed["archive"], listed["own_key"]) == (name, True)

    status, view = await _fetch(bench, {"id": listed["id"]})
    assert (status, view["copying"]["fetch_name"]) == (202, name)
    status, again = await _fetch(bench, {"id": listed["id"]})
    assert again["error"]["code"] == "backup_drive.fetch_running"
    bench.google.state.script["media"].append((503, "backendError"))
    await bench.loop.round()  # at once, whenever the next copy is due
    now = await bench.copying()
    assert (now["fetch_name"], now["fetch_code"], now["doing"]) == (None, None, None)
    [back] = bench.directory.glob("upload-*.tar")
    assert back.read_bytes() == plain
    assert verify_archive(back) == []


async def test_another_servers_copy_needs_its_key(bench: Bench) -> None:
    """The case it is for: the old server is gone, this one is new."""
    await bench.connect()
    old = sealing.new_key()
    name = await bench.archive(1)
    await bench.work()
    [ours] = bench.google.state.copies()
    plain = _opened(ours, await _key(bench))
    with (bench.directory / name).open("rb") as source:
        sealed = sealing.Sealed(source, len(plain), sealing.parse_key(old))
        content = sealed.read_at(0, sealed.size)
    key_id = sealing.key_id(sealing.parse_key(old)).hex()
    bench.google.state.files["old"] = Stored(
        "old", ours.name, ours.mime, {**ours.marks, "key": key_id}, ours.parents, content
    )
    items = (await bench.owner.get(f"{DRIVE}/copies")).json()["items"]
    assert {item["id"]: item["own_key"] for item in items} == {"old": False, ours.id: True}

    for key, code in (
        (None, "backup_drive.key_required"),
        ("nonsense", "sealing.key_invalid"),
        (sealing.new_key(), "sealing.key_wrong"),
    ):
        status, body = await _fetch(bench, {"id": "old", "key": key})
        assert (status, body["error"]["code"]) == (422, code)
    status, _ = await _fetch(bench, {"id": "old", "key": old.lower().replace("-", " ")})
    assert status == 202
    row = await bench.row()
    assert row.fetch_key_ref is not None and old not in row.fetch_key_ref
    await bench.loop.round()
    [back] = bench.directory.glob("upload-*.tar")
    assert hashlib.sha256(back.read_bytes()).digest() == hashlib.sha256(plain).digest()
    assert (await bench.row()).fetch_key_ref is None


@pytest.mark.parametrize("what", ["damaged", "gone", "no_space", "no_archive"])
async def test_a_copy_that_does_not_come_back_says_why(
    what: str, bench: Bench, monkeypatch: pytest.MonkeyPatch
) -> None:
    await bench.connect()
    await bench.archive(1)
    await bench.work()
    [copy] = bench.google.state.copies()
    assert (await _fetch(bench, {"id": copy.id}))[0] == 202
    code = {
        "damaged": "sealing.damaged",
        "gone": "backup_drive.copy_gone",
        "no_space": "backup_drive.no_space",
        "no_archive": "backup_drive.copy_invalid",
    }[what]
    if what == "damaged":
        copy.content = copy.content[:-UNIT] + bytes(UNIT)
    elif what == "gone":
        del bench.google.state.files[copy.id]
    elif what == "no_space":
        monkeypatch.setattr(fetching, "SPARE_BYTES", 2**62)
    else:
        path = bench.directory.parent / "junk"
        path.write_bytes(b"no archive" * 100)
        key = sealing.parse_key(await _key(bench))
        with path.open("rb") as source:
            sealed = sealing.Sealed(source, 1000, key)
            copy.content = sealed.read_at(0, sealed.size)
    await bench.loop.round()
    now = await bench.copying()
    assert (now["fetch_code"], now["fetch_name"], now["failures"]) == (code, None, 0)
    assert [p.name for p in bench.directory.iterdir() if "upload-" in p.name] == []


async def test_a_key_rotation_takes_the_recovery_key_along(
    bench: Bench, monkeypatch: pytest.MonkeyPatch
) -> None:
    await bench.connect()
    key = await _key(bench)
    monkeypatch.setattr(get_settings(), "secret_key_previous", SecretStr("d" * 48))
    monkeypatch.setattr(get_settings(), "secret_key", SecretStr("e" * 48))
    async with bench.db.database.session_factory() as session, session.begin():
        await rotate_secrets(session)
    monkeypatch.setattr(get_settings(), "secret_key_previous", None)
    row = await bench.row()
    assert secrets.resolve(row.key_ref).get_secret_value() == key
    assert await _key(bench) == key
