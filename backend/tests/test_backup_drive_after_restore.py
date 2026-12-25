"""What the final review of the backup copies in Google Drive found around a restore: an
app secret nobody can read is said and entered anew in place, a lost connection is told,
and an old failure of a fetch goes away."""

import pytest
from pydantic import SecretStr
from sqlalchemy import delete, select, text, update

from app.core.config import get_settings
from app.modules.audit.models import AuditLog
from app.modules.backup_drive.models import BackupDrive
from app.modules.backup_drive.restored import Running, settle
from app.modules.messaging.notification_models import Notification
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

__all__ = [
    "_copies_stub",
    "_oauth_stub",
    "bench",
    "copies_google",
    "copies_stub",
    "oauth_stub",
    "public_url",
]


async def test_an_app_secret_nobody_can_read_is_entered_anew_in_place(
    bench: Bench, monkeypatch: pytest.MonkeyPatch
) -> None:
    await bench.connect()
    monkeypatch.setattr(get_settings(), "secret_key", SecretStr("e" * 48))
    version = (await bench.copying())["version"]
    r = await bench.owner.post(f"{DRIVE}/key/new", json={"version": version})
    assert r.status_code == 200, r.text
    before = await bench.view()
    assert before["problem"] == "backup_drive.app_secret_unreadable"
    r = await bench.owner.post(f"{DRIVE}/connect")
    assert (r.status_code, r.json()["error"]["code"]) == (422, before["problem"])

    body = {"client_secret": "the-secret-again", "version": before["app"]["version"]}
    r = await bench.owner.patch(f"{DRIVE}/app", json=body)
    assert r.status_code == 200, r.text
    assert "the-secret-again" not in r.text
    after = r.json()
    assert after["problem"] is None
    # The same app: the redirect address registered at Google still holds.
    assert after["app"]["callback_url"] == before["app"]["callback_url"]
    r = await bench.owner.patch(f"{DRIVE}/app", json=body)
    assert (r.status_code, r.json()["error"]["code"]) == (409, "oauth_client.version_conflict")


async def test_a_secret_needs_an_app(bench: Bench) -> None:
    r = await bench.owner.patch(f"{DRIVE}/app", json={"client_secret": "x", "version": 1})
    assert (r.status_code, r.json()["error"]["code"]) == (409, "backup_drive.app_required")


async def _told(bench: Bench) -> bool:
    async with bench.db.database.session_factory() as session:
        return "backup_drive" in (await session.scalars(select(Notification.reason))).all()


@pytest.mark.parametrize("active", [True, False])
@pytest.mark.parametrize("how", ["no_row", "not_connected", "consent_missing"])
async def test_owners_are_told_when_a_restore_takes_the_connection_away(
    bench: Bench, how: str, active: bool
) -> None:
    await bench.connect()
    was = await bench.row()
    async with bench.db.database.session_factory() as session, session.begin():
        if how == "no_row":  # the archive is from before Google was connected
            await session.execute(delete(BackupDrive))
        elif how == "consent_missing":
            await session.execute(text("UPDATE backup_drive SET state = 'needs_reconnect'"))
        else:  # or from a time it was disconnected
            await session.execute(text("UPDATE backup_drive SET connector_id = NULL"))
        await settle(session, was.org_id, Running(was.source_id, active=active))
    assert await _told(bench) is active


@pytest.mark.parametrize(
    ("code", "after"),
    [("google.timeout", None), ("backup_drive.copy_invalid", "backup_drive.copy_invalid")],
)
async def test_the_next_good_copy_ends_only_what_google_was_the_cause_of(
    bench: Bench, code: str, after: str | None
) -> None:
    await bench.connect()
    async with bench.db.database.session_factory() as session, session.begin():
        await session.execute(update(BackupDrive).values(fetch_code=code))
    await bench.archive(1)
    await bench.work()
    assert (await bench.copying())["fetch_code"] == after


async def test_the_audit_of_a_fetch_names_no_archive(bench: Bench) -> None:
    await bench.connect()
    name = await bench.archive(1)
    await bench.work()
    copy = (await bench.owner.get(f"{DRIVE}/copies")).json()["items"][0]
    r = await bench.owner.post(f"{DRIVE}/fetch", json={"id": copy["id"]})
    assert r.status_code == 202, r.text
    async with bench.db.database.session_factory() as session:
        found = (
            await session.scalars(
                select(AuditLog).where(AuditLog.action == "backup.drive_fetch_requested")
            )
        ).all()
    assert len(found) == 1
    assert name not in str(found[0].details)
