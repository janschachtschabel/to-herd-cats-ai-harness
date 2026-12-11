"""Subscription fixtures (plan M10 task 8b): `ics_stub` (a local https server for
`.ics` addresses, reset per test) and `ics_egress` (the egress guard resolving
`ics.test` and `other.test` to 127.0.0.1 and `private.test` to a private address,
trusting the stub's certificate; `HERD_CALENDAR_ALLOWED_HOSTS` lists `ics.test` alone,
so only the stub's own name may reach the loopback address)."""

import ssl
from collections.abc import Iterator

import pytest

from app.core import egress
from app.core.config import get_settings
from app.core.egress import Network
from tests.support.ics_stub import IcsStub

ADDRESSES = {"ics.test": "127.0.0.1", "other.test": "127.0.0.1", "private.test": "10.9.8.7"}


async def resolve_ics_names(host: str, port: int) -> list[str]:
    found = ADDRESSES.get(host.rstrip(".").lower())
    if found is None:
        raise OSError("unknown name")
    return [found]


@pytest.fixture(scope="session")
def _ics_stub() -> Iterator[IcsStub]:
    stub = IcsStub().start()
    yield stub
    stub.stop()


@pytest.fixture
def ics_stub(_ics_stub: IcsStub) -> Iterator[IcsStub]:
    _ics_stub.state.reset()
    yield _ics_stub
    _ics_stub.state.reset()


@pytest.fixture
def ics_egress(ics_stub: IcsStub, monkeypatch: pytest.MonkeyPatch) -> IcsStub:
    context = ssl.create_default_context(cafile=str(ics_stub.cert_path))
    monkeypatch.setattr(
        egress, "_network", Network(resolver=resolve_ics_names, ssl_context=context)
    )
    monkeypatch.setattr(get_settings(), "calendar_allowed_hosts", "ics.test")
    return ics_stub
