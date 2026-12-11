"""Google Calendar fixtures (plan M10 task 14): `google_stub` (the local https stand-in
for the Calendar API, reset per test, `tests/support/google_calendar_stub.py`) and
`google_egress` (the egress guard resolving `*.test` to 127.0.0.1, which it may dial,
and trusting the Google and the OAuth stub's certificates), plus the provider and an
access for the stub. Test modules import the fixtures (`__all__`)."""

import ipaddress
import ssl
from collections.abc import AsyncIterator, Iterator
from contextlib import asynccontextmanager
from datetime import UTC, datetime, timedelta

import pytest
from pydantic import SecretStr
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core import egress, secrets
from app.core.config import get_settings
from app.core.egress import Network
from app.modules.calendars.models import Calendar, CalendarColor, CalendarKind
from app.modules.calendars.sync.google.provider import GoogleProvider
from app.modules.calendars.sync.models import CalendarAccount, CalendarLink, LinkMode, Provider
from app.modules.calendars.sync.provider import Access, LinkState
from app.modules.oauth import tokens
from app.modules.spaces.models import Space, SpaceKind
from app.modules.users.models import User
from tests.factories_calendar_sync import Linked, switch
from tests.factories_mcp import resolve_test_names
from tests.factories_oauth import _oauth_stub, oauth_stub
from tests.factories_purposes import calendar_client, calendar_connector
from tests.real_db import RealDb
from tests.support.clock import SettableClock
from tests.support.google_calendar_stub import GoogleStub
from tests.support.oauth_stub import Grant, OAuthStub

__all__ = ["_google_stub", "_oauth_stub", "google_egress", "google_stub", "oauth_stub"]

TOKEN = "ya29.stub-access-token-1"
REFRESH = "1//stub-refresh-token"
CAL = "anna@example.com"


@pytest.fixture(scope="session")
def _google_stub() -> Iterator[GoogleStub]:
    stub = GoogleStub().start()
    yield stub
    stub.stop()


@pytest.fixture
def google_stub(_google_stub: GoogleStub) -> Iterator[GoogleStub]:
    _google_stub.state.reset()
    yield _google_stub
    _google_stub.state.reset()


@pytest.fixture
def google_egress(
    google_stub: GoogleStub, oauth_stub: OAuthStub, monkeypatch: pytest.MonkeyPatch
) -> GoogleStub:
    context = ssl.create_default_context(cafile=str(google_stub.cert_path))
    context.load_verify_locations(cafile=str(oauth_stub.cert_path))
    network = Network(
        resolver=resolve_test_names,
        ssl_context=context,
        extra_allowed=(ipaddress.ip_network("127.0.0.1/32"),),
    )
    monkeypatch.setattr(egress, "_network", network)
    monkeypatch.setattr(get_settings(), "secret_key", SecretStr("s" * 48))  # `enc:` access
    monkeypatch.setattr(get_settings(), "secret_key_previous", None)
    return google_stub


def provider_for(stub: GoogleStub, page_size: int = 40) -> GoogleProvider:
    return GoogleProvider(base=stub.base, page_size=page_size)


def access_for(stub: GoogleStub, token: str = TOKEN) -> Access:
    return Access({"Authorization": f"Bearer {token}"}, (stub.origin,))


def state_of(cal: str = CAL, token: str | None = None, identity: str | None = CAL) -> LinkState:
    """The link's state as a round hands it over (`identity`: the account's own
    address, as `KnowsIdentity` names it)."""
    return LinkState(cal, token, "Europe/Berlin", identity)


def real_units(real_db: RealDb, monkeypatch: pytest.MonkeyPatch) -> None:
    """Token renewal's own transactions on the committed test database."""

    @asynccontextmanager
    async def unit() -> AsyncIterator[AsyncSession]:
        async with real_db.database.session_factory() as session, session.begin():
            yield session

    monkeypatch.setattr(tokens, "open_unit", unit)


async def google_linked(
    real_db: RealDb,
    stub: GoogleStub,
    oauth: OAuthStub,
    clock: SettableClock,
    *,
    token: str = TOKEN,
    refresh: str | None = REFRESH,
    mode: LinkMode = LinkMode.TWO_WAY,
) -> Linked:
    """The member's Google account (an OAuth connector through the organisation's app,
    its token `token`, renewable by `refresh` at the OAuth stub) and a link to `CAL`,
    whose origin is the stub's."""
    await switch(real_db, True)
    if CAL not in stub.state.calendars:
        stub.state.calendar(CAL, "Anna")
    if refresh is not None:
        oauth.state.refresh[refresh] = Grant(oauth.state.client_id, "", "", "calendar", None)
    async with real_db.database.session_factory() as session, session.begin():
        owner = await session.scalar(select(User).where(User.email == real_db.owner_email))
        user = await session.scalar(select(User).where(User.email == real_db.member_email))
        assert owner is not None and user is not None
        client = await calendar_client(session, owner, oauth)
        connector = await calendar_connector(session, user, client)
        connector.secret_ref = secrets.encrypt(token)
        connector.refresh_token_ref = secrets.encrypt(refresh) if refresh else None
        connector.token_expires_at = datetime.now(UTC) + timedelta(hours=1)
        space = await session.scalar(
            select(Space).where(Space.kind == SpaceKind.PERSONAL, Space.owner_user_id == user.id)
        )
        assert space is not None
        account = CalendarAccount(
            org_id=user.org_id,
            user_id=user.id,
            provider=Provider.GOOGLE,
            connector_id=connector.id,
            origins=[stub.origin],
            next_sync_at=clock.now(),
            version=1,
        )
        calendar = Calendar(
            org_id=user.org_id,
            space_id=space.id,
            name="Anna",
            color=CalendarColor.TEAL,
            kind=CalendarKind.EXTERNAL,
            time_zone="Europe/Berlin",
            version=1,
        )
        session.add_all([account, calendar])
        await session.flush()
        link = CalendarLink(
            org_id=user.org_id,
            account_id=account.id,
            calendar_id=calendar.id,
            space_id=space.id,
            remote_id=CAL,
            mode=mode,
            version=1,
        )
        session.add(link)
        await session.flush()
        return Linked(user.org_id, user.id, account.id, link.id, calendar.id, space.id, CAL)
