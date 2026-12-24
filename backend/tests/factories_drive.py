"""Google Drive fixtures (plan M11 task 2): `drive_stub` (the local https stand-in for
the Drive API, reset per test, `tests/support/google_drive_stub.py`) and `drive_egress`
(the egress guard resolving `*.test` to 127.0.0.1, which it may dial, trusting the
Drive and the OAuth stub's certificates, with a secret key for `enc:` tokens), plus
accesses: `fixed_access` (a token as it is, `renew` counted) and `drive_connected` (a
member's Drive connector on the committed test database, its token renewable at the
OAuth stub); `linked_file` (task 4: a file attached to a ticket, see `LinkedFile`; it
needs the fixtures of `factories_drive_accounts.py` and `people`). Test modules import the fixtures (`__all__`)."""

import ipaddress
import ssl
import uuid
from collections.abc import Iterator
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any

import pytest
from pydantic import SecretStr
from sqlalchemy import select

from app.core import egress, secrets
from app.core.config import get_settings
from app.core.egress import Network
from app.core.google_api import GoogleAccess
from app.modules.connectors.models import Connector, Purpose
from app.modules.integrations.models import IntegrationSetting
from app.modules.users.models import User
from tests.factories_integrations import app_of, personal_connector
from tests.factories_mcp import resolve_test_names
from tests.factories_oauth import _oauth_stub, oauth_stub
from tests.real_db import RealDb
from tests.support.google_drive_stub import DriveStub
from tests.support.oauth_stub import Grant, OAuthStub

__all__ = [
    "_drive_stub",
    "_oauth_stub",
    "drive_egress",
    "drive_stub",
    "linked_file",
    "oauth_stub",
]

TOKEN = "ya29.drive-access-token-1"
REFRESH = "1//drive-refresh-token"


@pytest.fixture(scope="session")
def _drive_stub() -> Iterator[DriveStub]:
    stub = DriveStub().start()
    yield stub
    stub.stop()


@pytest.fixture
def drive_stub(_drive_stub: DriveStub) -> Iterator[DriveStub]:
    _drive_stub.state.reset()
    yield _drive_stub
    _drive_stub.state.reset()


@pytest.fixture
def drive_egress(
    drive_stub: DriveStub, oauth_stub: OAuthStub, monkeypatch: pytest.MonkeyPatch
) -> DriveStub:
    context = ssl.create_default_context(cafile=str(drive_stub.cert_path))
    context.load_verify_locations(cafile=str(oauth_stub.cert_path))
    network = Network(
        resolver=resolve_test_names,
        ssl_context=context,
        extra_allowed=(ipaddress.ip_network("127.0.0.1/32"),),
    )
    monkeypatch.setattr(egress, "_network", network)
    monkeypatch.setattr(get_settings(), "secret_key", SecretStr("d" * 48))
    monkeypatch.setattr(get_settings(), "secret_key_previous", None)
    return drive_stub


@dataclass
class Renewals:
    """What `fixed_access` did: how often it was asked to renew."""

    count: int = 0


def fixed_access(
    stub: DriveStub, token: str = TOKEN, *, fresh: str | None = None
) -> tuple[GoogleAccess, Renewals]:
    """An access holding `token`; `renew` counts and, given `fresh`, takes it."""
    held = {"token": token}
    renewals = Renewals()

    async def headers() -> dict[str, str]:
        return {"Authorization": f"Bearer {held['token']}"}

    async def renew() -> None:
        renewals.count += 1
        if fresh is not None:
            held["token"] = fresh

    access = GoogleAccess(uuid.uuid4(), Purpose.DRIVE.value, headers, renew, (stub.origin,))
    return access, renewals


async def drive_connected(
    real_db: RealDb, oauth: OAuthStub, *, token: str = TOKEN, refresh: str | None = REFRESH
) -> uuid.UUID:
    """The member's Drive connector (OAuth, through the organisation's Drive app, its
    token `token`, renewable by `refresh` at the OAuth stub), committed; its id."""
    if refresh is not None:
        oauth.state.refresh[refresh] = Grant(oauth.state.client_id, "", "", "drive", None)
    async with real_db.database.session_factory() as session, session.begin():
        row = await session.get(IntegrationSetting, real_db.org_id)
        if row is None:
            session.add(IntegrationSetting(org_id=real_db.org_id, drive_enabled=True))
        else:
            row.drive_enabled = True
        await session.flush()
        owner = await session.scalar(select(User).where(User.email == real_db.owner_email))
        user = await session.scalar(select(User).where(User.email == real_db.member_email))
        assert owner is not None and user is not None
        client = await app_of(session, owner, oauth, Purpose.DRIVE)
        connector = await personal_connector(session, user, Purpose.DRIVE, client)
        connector.secret_ref = secrets.encrypt(token)
        connector.refresh_token_ref = secrets.encrypt(refresh) if refresh else None
        connector.token_expires_at = datetime.now(UTC) + timedelta(hours=1)
        await session.flush()
        return connector.id


async def connector_of(real_db: RealDb, connector_id: uuid.UUID) -> Connector:
    async with real_db.database.session_factory() as session:
        found = await session.get(Connector, connector_id)
        assert found is not None
        session.expunge(found)
        return found


LINKS = "/api/drive/links"
REPORT = "f-report"  # the file `linked_file` attaches
REPORT_NAME = "Quartalsbericht Nord.pdf"
# Every field a listed link shows (`DriveLinkOut`): nothing of the file beyond its title.
LINK_KEYS = frozenset(
    {
        "id",
        "target",
        "page_id",
        "ticket_id",
        "space_id",
        "file_id",
        "title",
        "mime",
        "kind",
        "web_link",
        "no_ai",
        "locked_elsewhere",
        "via_space",
        "added_by_type",
        "added_by_id",
        "created_at",
        "walked_at",
        "walk_truncated",
        "convertible",
        "copyable",
        "version",
    }
)


def target_links(kind: str, ref: object) -> str:
    """The links of a target: `ticket` (its number), `page` or `space` (their ids)."""
    return f"/api/{kind}s/{ref}/drive-links"


@dataclass
class LinkedFile:
    """Space „Nord“ (alice editor, bob moderator, carol viewer), the switch on, alice's
    own connection (`alice_token`) and the space's (`space_token`, made by bob), a
    ticket of alice's and `link`: `REPORT` (only alice's token opens it) attached to the
    ticket through her connection, as the answer said it."""

    space: Any
    ticket: dict[str, Any]
    link: dict[str, Any]
    alice_account: str
    space_account: str
    alice_token: str
    space_token: str


@pytest.fixture
async def linked_file(
    people: Any, make_space: Any, drive_app: Any, drive_google: DriveStub, oauth_stub: OAuthStub
) -> LinkedFile:
    # Imported here: those modules import this one.
    from app.modules.spaces.models import SpaceKind, SpaceRole  # noqa: PLC0415
    from tests.factories_drive_accounts import connect  # noqa: PLC0415
    from tests.factories_integrations import switch_on  # noqa: PLC0415
    from tests.factories_tickets import new_ticket  # noqa: PLC0415

    users = people.users
    space = await make_space(
        SpaceKind.TEAM,
        "Nord",
        members=[
            (users["alice"], SpaceRole.EDITOR),
            (users["bob"], SpaceRole.MODERATOR),
            (users["carol"], SpaceRole.VIEWER),
        ],
    )
    await switch_on(people.admin, mail=False)
    mine = await connect(people.alice, oauth_stub, drive_app)
    alice_token = oauth_stub.state.issued[-1]
    theirs = await connect(people.bob, oauth_stub, drive_app, space_id=space.id)
    space_token = oauth_stub.state.issued[-1]
    assert (mine.status, theirs.status) == ("connected", "connected")
    stub = drive_google
    stub.state.add(REPORT, REPORT_NAME, mime="application/pdf", content=b"%PDF report")
    stub.state.only[REPORT] = {alice_token}
    ticket = await new_ticket(people.alice, space.id, "Bericht prüfen")
    r = await people.alice.post(
        target_links("ticket", ticket["number"]),
        json={"account_id": mine.account["id"], "file_id": REPORT},
    )
    assert r.status_code == 201, r.text
    return LinkedFile(
        space,
        ticket,
        r.json(),
        mine.account["id"],
        theirs.account["id"],
        alice_token,
        space_token,
    )
