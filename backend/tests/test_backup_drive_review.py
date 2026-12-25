"""What the first review of the backup copies in Google Drive found (RG-1 to RG-12), each
as a test of what holds since."""

import asyncio
import os
import subprocess
import sys
from datetime import timedelta
from pathlib import Path
from typing import Any

import pytest
from pydantic import SecretStr
from sqlalchemy import select, update

from app.core.config import get_settings
from app.modules.ai.secret_rotation import rotate_secrets
from app.modules.backup_drive import consent as backup_consent
from app.modules.backup_drive.models import BackupDrive
from app.modules.backup_drive.restored import Running, settle
from app.modules.backups import archives
from app.modules.connectors.models import Connector
from app.ops import sealing
from app.ops.replace_steps import drive_running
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
from tests.real_db import waiting_for_locks

__all__ = [
    "_copies_stub",
    "_oauth_stub",
    "bench",
    "copies_google",
    "copies_stub",
    "oauth_stub",
    "public_url",
]


async def _keep(bench: Bench, keep: int) -> None:
    version = (await bench.copying())["version"]
    r = await bench.owner.put(f"{DRIVE}/settings", json={"keep": keep, "version": version})
    assert r.status_code == 200, r.text


async def test_a_damaged_copy_that_could_not_be_deleted_never_counts(bench: Bench) -> None:
    """The checksum differs, the delete answers 503: the next round takes the damaged
    file for "there already", records it as good and clears a whole one for it."""
    await bench.connect()
    await _keep(bench, 1)
    good = await bench.archive(1)
    await bench.work()
    await bench.archive(2)
    bench.google.state.corrupt = True
    bench.google.state.script["delete"].append((503, "backendError"))
    await bench.work()
    bench.google.state.corrupt = False
    await bench.work()
    left = bench.google.state.copies()
    damaged = [copy for copy in left if copy.digest is not None]
    assert (await bench.copying())["last_code"] is None  # recorded as a success
    assert not damaged, f"damaged copy kept, good one there: {good + '.enc' in str(left)}"


async def test_an_upload_nobody_found_good_goes_before_the_next(bench: Bench) -> None:
    await bench.connect()
    await bench.archive(1)
    bench.google.state.script["keep"] += [(400, "badRequest")]
    await bench.work()
    state = bench.google.state
    assert not state.copies() and (await bench.copying())["last_code"] == "google.http_400"
    [left] = [f.id for f in state.files.values() if f.marks["herdBackup"] == "sending"]
    await bench.work()
    [copy] = state.copies()
    assert left not in state.files and copy.id != left


async def test_one_press_under_a_wrong_secret_key_keeps_the_recovery_key(
    bench: Bench, monkeypatch: pytest.MonkeyPatch
) -> None:
    """HERD_SECRET_KEY is wrong for a while; "connect" (no consent needed) replaces the
    recovery key for good. With the right key back neither one can be read."""
    await bench.connect()
    await bench.archive(1)
    await bench.work()
    [copy] = bench.google.state.copies()
    before = await bench.copying()
    right = get_settings().secret_key
    monkeypatch.setattr(get_settings(), "secret_key", SecretStr("e" * 48))
    r = await bench.owner.post(f"{DRIVE}/connect")
    assert (r.status_code, r.json()["error"]["code"]) == (422, "backup_drive.app_secret_unreadable")
    # With the client secret entered anew the recovery key still stops it.
    app = (await bench.view())["app"]
    body = {"client_secret": "the-secret", "version": app["version"]}
    assert (await bench.owner.patch(f"{DRIVE}/app", json=body)).status_code == 200
    r = await bench.owner.post(f"{DRIVE}/connect")
    assert (r.status_code, r.json()["error"]["code"]) == (409, "backup_drive.key_unreadable")
    monkeypatch.setattr(get_settings(), "secret_key", right)
    now = await bench.copying()
    assert copy.marks["key"] == before["key_id"]
    assert (now["key_readable"], now["key_id"]) == (True, before["key_id"])


async def test_a_restored_clone_never_clears_the_running_installations_copies(
    bench: Bench,
) -> None:
    """A rehearsal restored with the same HERD_SECRET_KEY has the same row: same key,
    same access. It waits for its owner, and its copies never push the others out."""
    await bench.connect()
    await _keep(bench, 2)
    await bench.archive(1)
    await bench.work()
    await bench.archive(2)
    await bench.work()
    production = {copy.id for copy in bench.google.state.copies()}
    # The clone: this row out of the archive, an empty backup directory, its own backups.
    for path in bench.directory.iterdir():
        path.unlink()
    was = await bench.row()
    async with bench.db.database.session_factory() as session, session.begin():
        await settle(session, was.org_id, None)
    now = await bench.copying()
    assert (now["state"], now["last_code"]) == ("needs_reconnect", "backup_drive.restored")
    await bench.archive(3)
    await bench.work()
    assert len(bench.google.state.copies()) == 2  # nothing of its own accord
    assert await bench.consent() == "connected"
    for hour in (4, 5, 6):
        await bench.archive(hour)
        await bench.work()
    left = {copy.id for copy in bench.google.state.copies()}
    assert production <= left
    assert len(left) == 4  # and two of its own


async def test_the_same_installation_taken_back_goes_on(bench: Bench) -> None:
    await bench.connect()
    was = await bench.row()
    async with bench.db.database.engine.connect() as conn:
        running = await drive_running(conn)
    assert running == Running(was.source_id, connected=True)
    async with bench.db.database.session_factory() as session, session.begin():
        await session.execute(
            update(BackupDrive).values(doing="copy", fetch_id="f1", fetch_name="a.tar")
        )
        await settle(session, was.org_id, running)
    now = await bench.row()
    assert (now.state, now.source_id) == ("active", was.source_id)
    assert (now.doing, now.fetch_id, now.fetch_name) == (None, None, None)


async def test_a_new_recovery_key_only_in_place_of_one_nobody_can_read(
    bench: Bench, monkeypatch: pytest.MonkeyPatch
) -> None:
    await bench.connect()
    before = await bench.copying()
    asked = {"version": before["version"]}
    r = await bench.owner.post(f"{DRIVE}/key/new", json=asked)
    assert (r.status_code, r.json()["error"]["code"]) == (409, "backup_drive.key_readable")
    monkeypatch.setattr(get_settings(), "secret_key", SecretStr("e" * 48))
    r = await bench.owner.post(f"{DRIVE}/key/new", json={"version": before["version"] - 1})
    assert r.json()["error"]["code"] == "backup_drive.version_conflict"
    r = await bench.owner.post(f"{DRIVE}/key/new", json=asked)
    assert r.status_code == 200, r.text
    now = r.json()["copying"]
    assert now["key_readable"] and now["key_id"] != before["key_id"]
    assert now["key_saved_at"] is None


async def test_a_refusal_from_before_the_new_consent_does_not_undo_it(bench: Bench) -> None:
    """The consent ends while the worker's request with the old access is under way."""
    await bench.connect()
    await bench.archive(1)
    running = asyncio.get_running_loop()
    seen: list[str] = []

    def listed() -> None:
        seen.append("list")
        if len(seen) == 2:  # the repeat after the renewal
            asyncio.run_coroutine_threadsafe(bench.consent(), running).result(20)

    bench.google.state.on["list"] = listed
    bench.google.state.script["list"] += [(401, "authError")] * 2
    await bench.work()
    assert (await bench.row()).state == "active"


async def test_connecting_and_the_end_of_a_consent_do_not_deadlock(bench: Bench) -> None:
    """`finish` locks connector then row; `connect` row, then the connector through
    `oauth_flow`'s foreign key."""
    await bench.connect()
    async with bench.db.database.session_factory() as session:
        row = (await session.scalars(select(BackupDrive))).one()
        org_id, connector_id = row.org_id, row.connector_id
        await session.rollback()
        assert connector_id is not None
        await session.scalar(
            select(Connector).where(Connector.id == connector_id).with_for_update()
        )
        pressing = asyncio.create_task(bench.owner.post(f"{DRIVE}/connect"))
        await waiting_for_locks(bench.db, 1)
        await backup_consent.connected(session, org_id, connector_id, bench.clock.now())
        await session.commit()
    r = await pressing
    assert r.status_code == 200, r.text


async def test_an_outage_of_a_minute_does_not_begin_the_upload_anew(bench: Bench) -> None:
    await bench.connect()
    await bench.archive(1)
    puts = 0

    def put() -> None:
        nonlocal puts
        puts += 1
        if puts == 3:  # two pieces are there; Google is away for five tries (30 s)
            bench.google.state.script["put"] += [(503, "backendError")] * 5

    bench.google.state.on["put"] = put
    await bench.work()
    await bench.work()
    assert len(bench.google.state.copies()) == 1
    assert bench.google.state.kinds().count("begin") == 1


async def test_a_long_check_does_not_bring_the_copy_back_again_and_again(
    bench: Bench, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The lease is not renewed while `receive` reads the archive back; the other worker
    takes the fetch, its own check outlives its lease too, …"""
    await bench.connect()
    await bench.archive(1)
    await bench.work()
    [copy] = bench.google.state.copies()
    assert (await bench.owner.post(f"{DRIVE}/fetch", json={"id": copy.id})).status_code == 202
    running, checks = asyncio.get_running_loop(), 0
    true_check = archives.verify_archive

    def slow(path: Path) -> list[str]:
        nonlocal checks
        checks += 1
        if checks < 4:
            bench.clock.advance(timedelta(minutes=11))
            other = BackupDriveLoop(bench.db.database, clock=bench.clock, paused=lambda: False)
            asyncio.run_coroutine_threadsafe(other.round(), running).result(30)
        return true_check(path)

    monkeypatch.setattr(archives, "verify_archive", slow)
    await bench.loop.round()
    assert len(list(bench.directory.glob("upload-*.tar"))) == 1


async def test_every_marked_folder_is_looked_through(bench: Bench) -> None:
    """The folder lay in the bin (a new one was made) and was put back; the server is
    lost. The new one must find the newest copy."""
    await bench.connect()
    await bench.archive(1)
    await bench.work()
    [old] = bench.google.state.folders()
    old.trashed = True
    newest = await bench.archive(2)
    await bench.work()
    old.trashed = False
    async with bench.db.database.session_factory() as session, session.begin():
        await session.execute(update(BackupDrive).values(folder_id=None))  # a new server
    items = (await bench.owner.get(f"{DRIVE}/copies")).json()["items"]
    assert newest in [item["archive"] for item in items]


async def test_a_given_up_row_does_not_block_key_rotation(
    bench: Bench, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Restored without the old secret key; the owner lets Drive go altogether."""
    await bench.connect()
    monkeypatch.setattr(get_settings(), "secret_key", SecretStr("e" * 48))
    version = (await bench.copying())["version"]
    assert (await bench.owner.delete(f"{DRIVE}/connect?version={version}")).status_code == 204
    app = (await bench.view())["app"]
    assert (await bench.owner.delete(f"{DRIVE}/app?version={app['version']}")).status_code == 204
    monkeypatch.setattr(get_settings(), "secret_key_previous", SecretStr("e" * 48))
    monkeypatch.setattr(get_settings(), "secret_key", SecretStr("f" * 48))
    async with bench.db.database.session_factory() as session, session.begin():
        await rotate_secrets(session)


async def test_a_refused_access_writes_nothing_in_maintenance(bench: Bench) -> None:
    await bench.connect()
    await bench.archive(1)
    paused = [False]
    bench.google.state.on["list"] = lambda: paused.__setitem__(0, True)
    bench.google.state.script["list"] += [(401, "authError")] * 2
    loop = BackupDriveLoop(bench.db.database, clock=bench.clock, paused=lambda: paused[0])
    before = (await bench.row()).version
    bench.clock.advance(timedelta(hours=1))
    await loop.round()
    row = await bench.row()
    assert (row.state, row.version) == ("active", before)


async def test_backups_dated_ahead_do_not_stop_the_copies_silently(bench: Bench) -> None:
    """One backup made while the clock ran a year ahead: it waits for its day."""
    await bench.connect()
    await bench.archive(24 * 365)
    await bench.work()
    name = await bench.archive(1)
    await bench.work()
    now: dict[str, Any] = await bench.copying()
    [copy] = bench.google.state.copies()
    assert (copy.name, now["last_code"]) == (name + ".enc", None)


def test_decrypt_writes_where_hard_links_are_not_possible(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """exFAT, SMB and some bind mounts: `link` is EPERM, after every byte was opened."""
    from app.ops.cli_decrypt import decrypt

    def refused(*_: object, **__: object) -> None:
        raise PermissionError(1, "Operation not permitted")

    source, key = tmp_path / "plain", sealing.parse_key(sealing.new_key())
    source.write_bytes(b"x" * 1000)
    with source.open("rb") as handle:
        sealed = sealing.Sealed(handle, 1000, key)
        (tmp_path / "copy.enc").write_bytes(sealed.read_at(0, sealed.size))
    monkeypatch.setattr(os, "link", refused)
    decrypt(tmp_path / "copy.enc", tmp_path / "out.tar", key)
    assert (tmp_path / "out.tar").read_bytes() == b"x" * 1000


def test_decrypt_needs_no_setting(tmp_path: Path) -> None:
    root = Path(__file__).resolve().parents[1]
    source, key = tmp_path / "plain", sealing.new_key()
    source.write_bytes(b"x" * 1000)
    with source.open("rb") as handle:
        sealed = sealing.Sealed(handle, 1000, sealing.parse_key(key))
        (tmp_path / "copy.enc").write_bytes(sealed.read_at(0, sealed.size))
    done = subprocess.run(  # noqa: S603
        [sys.executable, "-m", "app.ops", "backup", "decrypt", str(tmp_path / "copy.enc")]
        + ["--out", str(tmp_path / "out.tar")],
        input=key + "\n",
        text=True,
        capture_output=True,
        env={"PATH": os.environ["PATH"], "PYTHONPATH": str(root)},
        cwd=tmp_path,
        check=False,
    )
    assert done.returncode == 0, done.stdout + done.stderr[-600:]
