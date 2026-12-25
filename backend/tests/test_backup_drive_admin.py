"""Backup copies in Google Drive as an owner sets them up (plan backup nach Google Drive,
task 4): the app, the consent, the recovery key, letting go, and who may do any of it."""

from datetime import timedelta
from typing import Any

import pytest
from pydantic import SecretStr
from sqlalchemy import select

from app.core.config import get_settings
from app.modules.audit.models import AuditLog
from app.modules.connectors.models import Connector
from app.modules.oauth.models import OAuthClient
from app.ops import sealing
from tests.factories import login
from tests.factories_backup_drive import (
    DRIVE,
    SECRET,
    Bench,
    _copies_stub,
    _oauth_stub,
    bench,
    copies_google,
    copies_stub,
    oauth_stub,
    public_url,
)
from tests.real_db import MakeRealClient

__all__ = [
    "_copies_stub",
    "_oauth_stub",
    "bench",
    "copies_google",
    "copies_stub",
    "oauth_stub",
    "public_url",
]


async def _audits(bench: Bench) -> list[AuditLog]:
    async with bench.db.database.session_factory() as session:
        rows = await session.scalars(select(AuditLog).order_by(AuditLog.created_at, AuditLog.id))
        return [row for row in rows if row.action.startswith("backup.drive")]


async def test_an_owner_connects_google_drive(bench: Bench) -> None:
    assert await bench.view() == {"problem": None, "app": None, "copying": None}
    made = await bench.app()
    assert made["app"]["callback_url"].endswith(f"/{made['app']['id']}/callback")
    assert SECRET not in str(made)

    r = await bench.owner.post(f"{DRIVE}/connect")
    assert "drive.file" in r.json()["authorization_url"]
    waiting = await bench.copying()
    assert (waiting["connected"], waiting["state"]) == (True, "needs_reconnect")
    assert waiting["last_code"] is None

    assert await bench.consent() == "connected"
    now = await bench.copying()
    assert (now["state"], now["keep"], now["key_saved_at"]) == ("active", 14, None)
    assert now["key_readable"] is True
    assert now["key_id"] == waiting["key_id"]  # pressed twice: one row, one key

    async with bench.db.database.session_factory() as session:
        connector = (await session.scalars(select(Connector))).one()
        app = (await session.scalars(select(OAuthClient))).one()
    assert (connector.purpose, connector.scope, connector.owner_id) == ("backup", "shared", None)
    assert app.scopes == "https://www.googleapis.com/auth/drive.file"


async def test_the_recovery_key_is_shown_and_noted(bench: Bench) -> None:
    await bench.connect()
    r = await bench.owner.post(f"{DRIVE}/key")
    assert r.headers["cache-control"] == "no-store"
    key = r.json()["key"]
    shown = await bench.copying()
    assert sealing.key_id(sealing.parse_key(key)).hex() == shown["key_id"]
    saved = (await bench.owner.post(f"{DRIVE}/key/saved")).json()["copying"]
    assert saved["key_saved_at"] is not None
    actions = [(a.action, a.details or {}) for a in await _audits(bench)]
    assert ("backup.drive_key_shown", {}) in actions
    assert ("backup.drive_key_saved", {}) in actions
    assert key not in str(actions)


async def test_how_many_copies_stay_is_set_at_a_version(bench: Bench) -> None:
    await bench.connect()
    version = (await bench.copying())["version"]
    r = await bench.owner.put(f"{DRIVE}/settings", json={"keep": 3, "version": version})
    assert r.json()["copying"]["keep"] == 3
    r = await bench.owner.put(f"{DRIVE}/settings", json={"keep": 4, "version": version})
    assert (r.status_code, r.json()["error"]["code"]) == (409, "backup_drive.version_conflict")
    for keep in (0, 91):
        r = await bench.owner.put(f"{DRIVE}/settings", json={"keep": keep, "version": version + 1})
        assert r.status_code == 422


async def test_letting_go_keeps_the_key_and_connecting_again_uses_it(bench: Bench) -> None:
    await bench.connect()
    before = await bench.copying()
    app = (await bench.view())["app"]
    r = await bench.owner.delete(f"{DRIVE}/app?version={app['version']}")
    assert r.json()["error"]["code"] == "oauth_client.in_use"

    r = await bench.owner.delete(f"{DRIVE}/connect?version={before['version']}")
    assert r.status_code == 204, r.text
    gone = await bench.copying()
    assert (gone["connected"], gone["key_id"]) == (False, before["key_id"])
    async with bench.db.database.session_factory() as session:
        assert (await session.scalars(select(Connector))).all() == []
    assert [r for r in bench.oauth.state.log if r.path.endswith("/revoke")]

    for method, path in (("POST", "copy"), ("GET", "copies")):
        r = await bench.owner.request(method, f"{DRIVE}/{path}")
        assert (r.status_code, r.json()["error"]["code"]) == (409, "backup_drive.not_connected")

    r = await bench.owner.delete(f"{DRIVE}/app?version={app['version']}")
    assert r.status_code == 204
    await bench.connect()
    assert (await bench.copying())["key_id"] == before["key_id"]


async def test_a_key_that_cannot_be_read_any_more_is_replaced(
    bench: Bench, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A restore on a server with another HERD_SECRET_KEY."""
    await bench.connect()
    before = await bench.copying()
    await bench.owner.post(f"{DRIVE}/key/saved")
    monkeypatch.setattr(get_settings(), "secret_key", SecretStr("e" * 48))
    assert (await bench.copying())["key_readable"] is False
    r = await bench.owner.post(f"{DRIVE}/key")
    assert r.json()["error"]["code"] == "backup_drive.key_unreadable"
    await bench.work()
    told = await bench.copying()
    assert (told["state"], told["last_code"]) == ("needs_reconnect", "google.credential_unreadable")
    # What was stored under the old key goes: disconnect, remove the app, begin anew.
    r = await bench.owner.delete(f"{DRIVE}/connect?version={told['version']}")
    assert r.status_code == 204, r.text
    app = (await bench.view())["app"]
    r = await bench.owner.delete(f"{DRIVE}/app?version={app['version']}")
    assert r.status_code == 204, r.text
    await bench.app()
    asked = {"version": (await bench.copying())["version"]}
    r = await bench.owner.post(f"{DRIVE}/key/new", json=asked)
    assert r.status_code == 200, r.text
    assert await bench.consent() == "connected"
    anew = await bench.copying()
    assert anew["key_id"] != before["key_id"]
    assert (anew["key_readable"], anew["key_saved_at"]) == (True, None)


@pytest.mark.parametrize("missing", ["secret_key", "backup_dir", "public_url"])
async def test_what_is_missing_is_said_before_connecting(
    missing: str, bench: Bench, monkeypatch: pytest.MonkeyPatch
) -> None:
    code = {
        "secret_key": "secrets.key_missing",
        "backup_dir": "backup_drive.no_directory",
        "public_url": "connector.oauth_unconfigured",
    }[missing]
    await bench.app()
    value = bench.directory / "gone" if missing == "backup_dir" else None
    monkeypatch.setattr(get_settings(), missing, value)
    assert (await bench.view())["problem"] == code
    r = await bench.owner.post(f"{DRIVE}/connect")
    assert (r.status_code, r.json()["error"]["code"]) == (422, code)


async def test_one_app_and_none_without_one(bench: Bench) -> None:
    r = await bench.owner.post(f"{DRIVE}/connect")
    assert r.json()["error"]["code"] == "backup_drive.app_required"
    await bench.app()
    body = {"client_id": "another", "client_secret": SECRET}
    r = await bench.owner.post(f"{DRIVE}/app", json=body)
    assert (r.status_code, r.json()["error"]["code"]) == (409, "backup_drive.app_exists")


@pytest.mark.parametrize(
    ("method", "path", "body"),
    [
        ("GET", "", None),
        ("POST", "/app", {"wrong": 1}),
        ("PATCH", "/app", {"wrong": 1}),
        ("DELETE", "/app", None),
        ("POST", "/connect", None),
        ("DELETE", "/connect", None),
        ("PUT", "/settings", {"wrong": 1}),
        ("POST", "/copy", None),
        ("GET", "/copies", None),
        ("POST", "/fetch", {"wrong": 1}),
        ("POST", "/key", None),
        ("POST", "/key/saved", None),
    ],
)
async def test_nobody_else_learns_of_it(
    method: str, path: str, body: Any, bench: Bench, make_real_client: MakeRealClient
) -> None:
    member = await make_real_client(csrf=True)
    await login(member, bench.db.member_email)
    r = await member.request(method, DRIVE + path, json=body)
    assert (r.status_code, r.json()["error"]["code"]) == (404, "backup.not_found")


async def test_another_account_gets_the_newest_backup_too(bench: Bench) -> None:
    await bench.connect()
    await bench.archive(1)
    await bench.work()
    assert len(bench.google.state.copies()) == 1
    bench.google.state.reset()  # another account: nothing there
    assert await bench.consent() == "connected"
    bench.clock.advance(timedelta(minutes=1))
    await bench.loop.round()
    assert len(bench.google.state.copies()) == 1
