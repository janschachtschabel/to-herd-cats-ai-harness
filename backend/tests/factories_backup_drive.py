"""Backup copies in Google Drive in tests: `copies_stub` (the writing half of the Drive
API, `tests/support/google_upload_stub.py`, reset per test) and `copies_google` (the
egress guard reaching it and the OAuth stub, a secret key, the client pointed at it).
`bench`
is an installation on the committed database (`real_db`) with its owner signed in, a
backup directory and the worker's loop at a clock of its own; `Bench.connect` takes the
owner's way: the app, Google's consent. Test modules import the fixtures (`__all__`)."""

import ipaddress
import ssl
import uuid
from collections.abc import Iterator
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import pytest
from httpx import AsyncClient
from pydantic import SecretStr
from sqlalchemy import select

from app.core import egress
from app.core.config import get_settings
from app.core.egress import Network
from app.core.google_api import GoogleAccess
from app.core.models_base import utcnow
from app.modules.backup_drive import client as copies
from app.modules.backup_drive import copying, fetching, pieces, preset, service
from app.modules.backup_drive.models import BackupDrive
from app.modules.connectors.models import Purpose
from app.ops.archive import ArchiveWriter
from app.worker.backup_drive import BackupDriveLoop
from tests.factories import login
from tests.factories_drive_accounts import consent
from tests.factories_mcp import resolve_test_names
from tests.factories_oauth import _oauth_stub, oauth_stub, public_url
from tests.real_db import MakeRealClient, RealDb
from tests.support.clock import SettableClock
from tests.support.google_upload_stub import UNIT, UploadStub
from tests.support.oauth_stub import OAuthStub
from tests.test_backup_archive import _manifest

__all__ = [
    "_copies_stub",
    "_oauth_stub",
    "bench",
    "copies_google",
    "copies_stub",
    "oauth_stub",
    "public_url",
]


@pytest.fixture(scope="session")
def _copies_stub() -> Iterator[UploadStub]:
    stub = UploadStub()
    stub.start()
    yield stub
    stub.stop()


@pytest.fixture
def copies_stub(_copies_stub: UploadStub) -> Iterator[UploadStub]:
    _copies_stub.state.reset()
    yield _copies_stub
    _copies_stub.state.reset()


@pytest.fixture
def copies_google(
    copies_stub: UploadStub, oauth_stub: OAuthStub, monkeypatch: pytest.MonkeyPatch
) -> UploadStub:
    context = ssl.create_default_context(cafile=str(copies_stub.cert_path))
    context.load_verify_locations(cafile=str(oauth_stub.cert_path))
    network = Network(
        resolver=resolve_test_names,
        ssl_context=context,
        extra_allowed=(ipaddress.ip_network("127.0.0.1/32"),),
    )
    monkeypatch.setattr(egress, "_network", network)
    monkeypatch.setattr(get_settings(), "secret_key", SecretStr("d" * 48))
    monkeypatch.setattr(get_settings(), "secret_key_previous", None)
    monkeypatch.setattr(copies, "BASE", f"{copies_stub.origin}/drive/v3")
    monkeypatch.setattr(copies, "UPLOAD_BASE", f"{copies_stub.origin}/upload/drive/v3")
    monkeypatch.setattr(copies, "ORIGINS", (copies_stub.origin,))
    return copies_stub


def access_to(stub: UploadStub, token: str = "ya29.backup") -> GoogleAccess:  # noqa: S107
    async def headers() -> dict[str, str]:
        return {"Authorization": f"Bearer {token}"}

    async def renew() -> None:
        return None

    return GoogleAccess(uuid.uuid4(), Purpose.BACKUP.value, headers, renew, (stub.origin,))


DRIVE = "/api/backups/drive"
SECRET = "client-SECRET-value-42"  # the OAuth stub's


@dataclass
class Bench:
    db: RealDb
    owner: AsyncClient
    google: UploadStub
    oauth: OAuthStub
    directory: Path
    clock: SettableClock
    loop: BackupDriveLoop
    waited: list[float]  # what a copy slept between its tries

    async def app(self) -> dict[str, Any]:
        body = {"client_id": "herd-client", "client_secret": SECRET}
        r = await self.owner.post(f"{DRIVE}/app", json=body)
        assert r.status_code == 201, r.text
        found: dict[str, Any] = r.json()
        return found

    async def consent(self) -> str:
        r = await self.owner.post(f"{DRIVE}/connect")
        assert r.status_code == 200, r.text
        return await consent(self.owner, self.oauth, r.json()["authorization_url"])

    async def connect(self) -> None:
        await self.app()
        assert await self.consent() == "connected"

    async def view(self) -> dict[str, Any]:
        r = await self.owner.get(DRIVE)
        assert r.status_code == 200, r.text
        found: dict[str, Any] = r.json()
        return found

    async def copying(self) -> dict[str, Any]:
        found: dict[str, Any] = (await self.view())["copying"]
        return found

    async def row(self) -> BackupDrive:
        async with self.db.database.session_factory() as session:
            return (await session.scalars(select(BackupDrive))).one()

    async def archive(self, hour: int, size: int = 3 * UNIT) -> str:
        """A good backup archive made at `hour` o'clock of a day in the past."""
        at = datetime(2026, 11, 15, tzinfo=UTC) + timedelta(hours=hour)
        name = f"herd-{at:%Y%m%dT%H%M%SZ}-0.1.0.tar"
        dump = self.directory.parent / "db.dump"
        dump.write_bytes(b"PGDMP" + bytes([hour % 251]) * size)
        writer = ArchiveWriter(self.directory / name)
        await writer.add_file("db.dump", dump)
        await writer.finish(
            _manifest(created_at=f"{at:%Y-%m-%dT%H:%M:%SZ}", files={"count": 0, "bytes": 0})
        )
        return name

    async def work(self) -> bool:
        """One round, the row due."""
        self.clock.advance(timedelta(hours=7))
        return await self.loop.round()


@pytest.fixture
async def bench(
    real_db: RealDb,
    make_real_client: MakeRealClient,
    copies_google: UploadStub,
    oauth_stub: OAuthStub,
    public_url: str,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> Bench:
    directory = tmp_path / "backups"
    directory.mkdir()
    settings, clock = get_settings(), SettableClock(utcnow())
    monkeypatch.setattr(settings, "backup_dir", directory)
    monkeypatch.setattr(service, "CLOCK", clock)
    monkeypatch.setattr(preset, "AUTHORIZATION_ENDPOINT", f"{oauth_stub.url}/authorize")
    monkeypatch.setattr(preset, "TOKEN_ENDPOINT", f"{oauth_stub.url}/token")
    monkeypatch.setattr(preset, "REVOCATION_ENDPOINT", f"{oauth_stub.url}/revoke")
    monkeypatch.setattr(preset, "ISSUER", oauth_stub.url)
    waited: list[float] = []

    async def noted(seconds: float) -> None:
        waited.append(seconds)

    monkeypatch.setattr(pieces, "sleep", noted)
    monkeypatch.setattr(copying, "PIECE", UNIT)
    monkeypatch.setattr(fetching, "PIECE", UNIT)
    owner = await make_real_client(csrf=True)
    await login(owner, real_db.owner_email)
    loop = BackupDriveLoop(real_db.database, clock=clock, paused=lambda: False)
    return Bench(real_db, owner, copies_google, oauth_stub, directory, clock, loop, waited)
