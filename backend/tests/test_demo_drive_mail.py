"""The demo's Drive and mail parts (app/demo/drive.py, app/demo/mail.py, M11):
with `--drive-stub` only, Team Nord connected to Drive through the OAuth stub's consent,
a folder at the space and a document at the epic; with `--mail-stub` only, the team
mailbox „Team Nord Post“ with its intake on, a customer's mail arrived and a draft, not
sent. Without them the demo makes neither. Through the public API only."""

from collections.abc import Awaitable, Callable
from datetime import UTC, datetime
from typing import Any

from httpx import AsyncClient

from app.demo import drive as demo_drive
from app.demo import mail as demo_mail
from app.demo.build import Seeded, seed
from app.modules.users.models import User
from scripts.demo_seed import main
from tests.factories import PASSWORD
from tests.factories_connectors import secret_key
from tests.factories_drive_accounts import (
    _drive_stub,
    _oauth_stub,
    drive_egress,
    drive_google,
    drive_stub,
    oauth_stub,
    public_url,
)
from tests.factories_mail import PASSWORD as MAIL_PASSWORD
from tests.factories_mail import USER, MailStubs, _mail_stubs, mail_egress, mail_stubs
from tests.support import google_drive_stub_process
from tests.support.google_drive_stub import DriveStub
from tests.support.imap_stub_box import Mail
from tests.support.oauth_stub import OAuthStub
from tests.test_demo_seed import DEMO_PASSWORD, _handle, demo  # noqa: F401 -- the fixture

__all__ = [
    "_drive_stub",
    "_mail_stubs",
    "_oauth_stub",
    "drive_egress",
    "drive_google",
    "drive_stub",
    "mail_egress",
    "mail_stubs",
    "oauth_stub",
    "public_url",
    "secret_key",
]


async def _get(client: AsyncClient, path: str, **params: Any) -> Any:
    response = await client.get(path, params=params)
    assert response.status_code == 200, response.text
    return response.json()


async def _seeded(
    make_client: Callable[..., Awaitable[AsyncClient]],
    owner: User,
    session: Any,
    **stubs: Any,
) -> tuple[Seeded, Callable[[str], Awaitable[AsyncClient]]]:
    async def connect() -> AsyncClient:
        return await make_client(csrf=True)

    seeded = await seed(
        connect,
        admin_email=owner.email,
        admin_password=PASSWORD,
        people_password=DEMO_PASSWORD,
        settle=lambda: _handle(session),
        wait_seconds=0,
        **stubs,
    )

    async def signed_in(key: str) -> AsyncClient:
        client = await connect()
        body = {"email": seeded.emails[key], "password": DEMO_PASSWORD}
        assert (await client.post("/api/auth/login", json=body)).status_code == 200
        return client

    return seeded, signed_in


async def test_without_stubs_the_demo_makes_no_drive_and_no_mail(
    demo: dict[str, Any],  # noqa: F811
) -> None:
    seeded, anna = demo["seeded"], demo["clients"]["anna"]
    assert seeded.drive == demo_drive.SeededDrive()
    assert seeded.mail == demo_mail.SeededMail()
    assert (await _get(anna, "/api/mailboxes", limit=100))["items"] == []
    assert (await _get(anna, f"/api/spaces/{seeded.space_id}/drive-links"))["items"] == []


async def test_with_a_drive_stub_team_nord_holds_a_folder_and_the_epic_a_document(
    make_client: Callable[..., Awaitable[AsyncClient]],
    owner_user: User,
    session: Any,
    drive_google: DriveStub,
    oauth_stub: OAuthStub,
    public_url: str,
) -> None:
    for body in google_drive_stub_process.SEEDED:
        google_drive_stub_process.add(drive_google.state, body)

    async def authorize(url: str) -> dict[str, str]:
        return oauth_stub.state.authorize(url)

    seeded, signed_in = await _seeded(
        make_client,
        owner_user,
        session,
        drive_stub=oauth_stub.url,
        drive_authorize=authorize,
    )
    assert seeded.drive.account_id is not None and len(seeded.drive.link_ids) == 2
    clara = await signed_in("clara")  # a reader of the space
    accounts = await _get(clara, f"/api/spaces/{seeded.space_id}/drive-account")
    assert accounts["state"] == "active" and accounts["label"] == demo_drive.LABEL
    on_space = (await _get(clara, f"/api/spaces/{seeded.space_id}/drive-links"))["items"]
    assert [(link["title"], link["kind"]) for link in on_space] == [("Projekt Kranich", "folder")]
    epic = seeded.tickets.numbers["Projekt Kranich"]
    on_epic = (await _get(clara, f"/api/tickets/{epic}/drive-links"))["items"]
    assert [link["title"] for link in on_epic] == ["Angebot Kranich"]
    details = await _get(clara, f"/api/drive/links/{on_epic[0]['id']}")
    assert details["access"] is True
    assert demo_drive.STUB_CLIENT_SECRET not in repr(seeded)


async def test_with_a_mail_stub_team_nord_has_a_mailbox_with_its_intake_a_mail_and_a_draft(
    make_client: Callable[..., Awaitable[AsyncClient]],
    owner_user: User,
    session: Any,
    mail_egress: MailStubs,
    secret_key: None,
) -> None:
    imap, smtp = mail_egress.imap["tls"], mail_egress.smtp["tls"]

    async def deliver(raw: bytes) -> None:
        with imap.state.lock:
            imap.state.box.put(Mail(raw, datetime.now(UTC)))

    stub = demo_mail.MailStub(
        imap_host="imap.test",
        imap_port=imap.port,
        smtp_host="smtp.test",
        smtp_port=smtp.port,
        user=USER,
        password=MAIL_PASSWORD,
        deliver=deliver,
    )
    seeded, signed_in = await _seeded(make_client, owner_user, session, mail_stub=stub)
    ben = await signed_in("ben")  # an editor of the space
    boxes = (await _get(ben, "/api/mailboxes", limit=100))["items"]
    assert [(b["label"], b["intake"], b["state"]) for b in boxes] == [
        (demo_mail.LABEL, True, "active")
    ]
    listed = await _get(ben, f"/api/mailboxes/{seeded.mail.mailbox_id}/messages")
    assert [m["subject"] for m in listed["items"]] == [demo_mail.SUBJECT]
    drafts = (await _get(ben, f"/api/mailboxes/{seeded.mail.mailbox_id}/drafts"))["items"]
    assert [(d["id"], d["state"], d["subject"]) for d in drafts] == [
        (seeded.mail.draft_id, "draft", "Angebot Wartung")
    ]
    assert smtp.state.messages == []  # nothing sent
    assert MAIL_PASSWORD not in repr(seeded) and MAIL_PASSWORD not in repr(stub)


def test_the_seed_takes_drive_and_mail_stub_addresses_by_argument(monkeypatch: Any) -> None:
    seen: list[Any] = []

    async def fake_main(*args: Any) -> int:
        seen.append(args)
        return 0

    monkeypatch.setattr("scripts.demo_seed._main", fake_main)
    drive, mail = "https://localhost:8106", "http://127.0.0.1:8114"
    assert main(["--admin", "a@example.com", "--drive-stub", drive, "--mail-stub", mail]) == 0
    assert drive in seen[-1] and mail in seen[-1]
    assert main(["--admin", "a@example.com"]) == 0
    assert drive not in seen[-1] and mail not in seen[-1]
