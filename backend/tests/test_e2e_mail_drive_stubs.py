"""Drive and mail at stubs for the browser tests and the demo (plan M11 task 22): the
launcher's Drive patch (`tests/support/e2e_drive.py`), the Drive stub as a process with
its seeded files and control routes (`google_drive_stub_process.py`, served here in
memory) and the IMAP and SMTP stubs as one process on fixed ports with the given
certificate (`mail_stub_process.py`)."""

import imaplib
import smtplib
import ssl
from collections.abc import AsyncIterator, Iterator
from pathlib import Path
from typing import Any

import httpx
import pytest

from app.core import google_transport
from app.modules.backup_drive import client, preset
from app.modules.drive import identity, reaching
from app.modules.drive.client import DRIVE_BASE
from tests.support import e2e_backup_drive, e2e_clock, e2e_drive, mail_stub_process
from tests.support.google_drive_stub_process import Served
from tests.support.openai_stub import self_signed

STUB = "https://localhost:24111/drive/v3"


def test_install_points_drive_and_its_identity_at_the_stub_and_undoes() -> None:
    undo = e2e_drive.install(STUB)
    try:
        assert (reaching.BASE, reaching.ORIGINS) == (STUB, ("https://localhost:24111",))
        assert (identity.BASE, identity.ORIGINS) == (STUB, ("https://localhost:24111",))
        assert google_transport.RULES.private_hosts == frozenset({"localhost"})
        assert not google_transport.RULES.allow_http
    finally:
        undo()
    assert reaching.BASE == identity.BASE == DRIVE_BASE
    assert google_transport.RULES.private_hosts == frozenset()


def test_install_refuses_plain_http() -> None:
    with pytest.raises(SystemExit, match="https"):
        e2e_drive.install("http://localhost:24111/drive/v3")


def test_the_backup_copies_go_to_the_stubs_and_back() -> None:
    before = (client.BASE, preset.TOKEN_ENDPOINT, google_transport.RULES)
    undo = e2e_backup_drive.install("https://localhost:24115 https://localhost:24106")
    try:
        assert client.UPLOAD_BASE == "https://localhost:24115/upload/drive/v3"
        assert client.ORIGINS == ("https://localhost:24115",)
        assert preset.TOKEN_ENDPOINT == "https://localhost:24106/token"
        assert google_transport.RULES.private_hosts == frozenset({"localhost"})
    finally:
        undo()
    assert (client.BASE, preset.TOKEN_ENDPOINT, google_transport.RULES) == before
    with pytest.raises(SystemExit, match="https"):
        e2e_backup_drive.install("http://localhost:1 https://localhost:2")


def test_the_launcher_serves_drive_from_the_stub_only_when_named(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Any
) -> None:
    seen: list[str] = []
    monkeypatch.setattr(e2e_drive, "install", seen.append)
    monkeypatch.setattr("app.launch.main", lambda: None)
    monkeypatch.setenv("HERD_ENVIRONMENT", "development")
    monkeypatch.setenv(e2e_clock.CLOCK_FILE, str(tmp_path / "offset"))
    monkeypatch.setattr(e2e_clock, "install", lambda path: lambda: None)
    monkeypatch.delenv(e2e_backup_drive.STUBS, raising=False)
    monkeypatch.delenv(e2e_drive.BASE, raising=False)
    e2e_clock.main()
    assert seen == []
    monkeypatch.setenv(e2e_drive.BASE, STUB)
    e2e_clock.main()
    assert seen == [STUB]


@pytest.fixture
async def drive() -> AsyncIterator[httpx.AsyncClient]:
    transport = httpx.ASGITransport(app=Served())
    async with httpx.AsyncClient(transport=transport, base_url="https://localhost") as http:
        yield http


ALL = {"supportsAllDrives": "true"}


async def test_the_drive_stub_serves_its_seeded_files_and_takes_new_ones(
    drive: httpx.AsyncClient,
) -> None:
    auth = {"Authorization": "Bearer any-token"}
    doc = await drive.get("/drive/v3/files/doc-angebot", params=ALL, headers=auth)
    assert doc.json()["name"] == "Angebot Kranich"
    assert doc.json()["parents"] == ["fold-kranich"]
    exported = await drive.get(
        "/drive/v3/files/doc-angebot/export", params={"mimeType": "text/markdown"}, headers=auth
    )
    assert exported.content.startswith(b"# Angebot Kranich")
    about = await drive.get(
        "/drive/v3/about", params={"fields": "user(permissionId)"}, headers=auth
    )
    assert about.json() == {"user": {"permissionId": "permission-1"}}
    added = {"id": "file-neu", "name": "Neu.txt", "parents": ["fold-kranich"], "content": "x"}
    assert (await drive.post("/_stub/files", json=added)).status_code == 200
    new = await drive.get("/drive/v3/files/file-neu", params=ALL, headers=auth)
    assert new.json()["size"] == "1"
    assert (await drive.get("/_stub/log")).json() == {"requests": 4}
    logged = (await drive.get("/_stub/requests")).json()["items"]
    assert [r["path"] for r in logged][0] == "/drive/v3/files/doc-angebot"
    assert "Authorization" not in str(logged)
    await drive.post("/_stub/reset")
    gone = await drive.get("/drive/v3/files/file-neu", params=ALL, headers=auth)
    assert gone.status_code == 404
    assert (await drive.get("/_stub/log")).json() == {"requests": 1}


@pytest.fixture
def mailhost(tmp_path: Path) -> Iterator[tuple[mail_stub_process.Mailhost, ssl.SSLContext]]:
    cert, key = self_signed(tmp_path, ["localhost"])
    # Port 0: the stubs take free ports themselves. A port probed beforehand could be
    # taken meanwhile, even by the second stub's own first listener.
    host = mail_stub_process.start(0, 0, str(cert), str(key))
    client = ssl.create_default_context(cafile=str(cert))
    yield host, client
    host.imap.stop()
    host.smtp.stop()


MAIL = (
    b"From: Kundin <kundin@kunde.example>\r\nTo: team@stub.example\r\n"
    b"Subject: Frage\r\nMessage-ID: <frage-1@kunde.example>\r\n\r\nHallo\r\n"
)


def _examine(port: int, context: ssl.SSLContext) -> bytes:
    with imaplib.IMAP4_SSL("localhost", port, ssl_context=context) as imap:
        user, password = mail_stub_process.USER, mail_stub_process.PASSWORD
        imap.authenticate("PLAIN", lambda _: f"\0{user}\0{password}".encode())
        status, data = imap.select("INBOX", readonly=True)
        assert status == "OK"
        return bytes(data[0])


def test_the_mail_stubs_take_a_mail_in_and_keep_what_was_sent(
    mailhost: tuple[mail_stub_process.Mailhost, ssl.SSLContext],
) -> None:
    host, context = mailhost
    assert host.put(MAIL) == 1
    assert _examine(host.imap.port, context) == b"1"
    with smtplib.SMTP_SSL("localhost", host.smtp.port, context=context) as smtp:
        smtp.login(mail_stub_process.USER, mail_stub_process.PASSWORD)
        smtp.sendmail("team@stub.example", ["kundin@kunde.example"], MAIL)
    [sent] = host.sent()
    assert sent["recipients"] == ["kundin@kunde.example"] and "Hallo" in sent["text"]
    assert host.log()["connections"] == 2
    host.reset()
    assert host.sent() == []
    assert _examine(host.imap.port, context) == b"0"
    assert host.imap.state.box.validity == 8  # a new UIDVALIDITY: the app reads anew
