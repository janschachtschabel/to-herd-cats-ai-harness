"""CalDAV fixtures (plan M10 task 15): `caldav_stub` (a local CalDAV server, reset per
test) and `caldav_egress` (the egress guard resolving `dav.test`, `home.test` and
`other.test` to 127.0.0.1 and `private.test` to a private address, trusting the stub's
certificate; `HERD_CALENDAR_ALLOWED_HOSTS` lists the stub's three names, so only they
may reach the loopback address)."""

import ssl
from collections.abc import Iterator

import pytest

from app.core import egress
from app.core.config import get_settings
from app.core.egress import Network
from tests.support.caldav_stub import CalDavStub

ADDRESSES = {
    "dav.test": "127.0.0.1",
    "home.test": "127.0.0.1",
    "other.test": "127.0.0.1",
    "private.test": "10.9.8.7",
}
ALLOWED = "dav.test,home.test,other.test"


async def resolve_dav_names(host: str, port: int) -> list[str]:
    found = ADDRESSES.get(host.rstrip(".").lower())
    if found is None:
        raise OSError("unknown name")
    return [found]


@pytest.fixture(scope="session")
def _caldav_stub() -> Iterator[CalDavStub]:
    stub = CalDavStub().start()
    yield stub
    stub.stop()


@pytest.fixture
def caldav_stub(_caldav_stub: CalDavStub) -> Iterator[CalDavStub]:
    _caldav_stub.state.reset()
    yield _caldav_stub
    _caldav_stub.state.reset()


@pytest.fixture
def caldav_egress(caldav_stub: CalDavStub, monkeypatch: pytest.MonkeyPatch) -> CalDavStub:
    context = ssl.create_default_context(cafile=str(caldav_stub.cert_path))
    monkeypatch.setattr(
        egress, "_network", Network(resolver=resolve_dav_names, ssl_context=context)
    )
    monkeypatch.setattr(get_settings(), "calendar_allowed_hosts", ALLOWED)
    return caldav_stub
