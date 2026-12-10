"""The Gmail stub for tests (plan M11 tasks 10 and 11): `gmail_stub` (the local https
stand-in for the Gmail API, `tests/support/gmail_stub.py`, reset per test),
`gmail_egress` (it reachable through the egress guard, `gmail/reaching.BASE` and
`ORIGINS` pointed at it) and `gmail_access` (an `Access` of kind `gmail` holding a
token the stub takes, nothing to renew). Test modules import the fixtures
(`__all__`)."""

import ipaddress
import ssl
import uuid
from collections.abc import Iterator

import pytest

from app.core import egress
from app.core.egress import Network
from app.modules.mail.gmail import reaching
from app.modules.mail.gmail_profile import fixed_access
from app.modules.mail.provider import Access
from tests.factories_mcp import resolve_test_names
from tests.support.gmail_stub import GmailStub

__all__ = ["_gmail_stub", "gmail_access", "gmail_egress", "gmail_stub"]

TOKEN = "ya29.gmail-test-token"  # noqa: S105 (a stub's token)
ADDRESS = "team.mail@example.com"


@pytest.fixture(scope="session")
def _gmail_stub() -> Iterator[GmailStub]:
    stub = GmailStub().start()
    yield stub
    stub.stop()


@pytest.fixture
def gmail_stub(_gmail_stub: GmailStub) -> Iterator[GmailStub]:
    _gmail_stub.state.reset()
    yield _gmail_stub
    _gmail_stub.state.reset()


def trusting(stub: GmailStub, *more: str) -> Network:
    context = ssl.create_default_context(cafile=str(stub.cert_path))
    for path in more:
        context.load_verify_locations(cafile=path)
    return Network(
        resolver=resolve_test_names,
        ssl_context=context,
        extra_allowed=(ipaddress.ip_network("127.0.0.1/32"),),
    )


def point_at(stub: GmailStub, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(reaching, "BASE", stub.base)
    monkeypatch.setattr(reaching, "ORIGINS", (stub.origin,))


@pytest.fixture
def gmail_egress(gmail_stub: GmailStub, monkeypatch: pytest.MonkeyPatch) -> GmailStub:
    monkeypatch.setattr(egress, "_network", trusting(gmail_stub))
    point_at(gmail_stub, monkeypatch)
    return gmail_stub


@pytest.fixture
def gmail_access(gmail_egress: GmailStub) -> Access:
    return Access(
        kind="gmail",
        username=ADDRESS,
        address=ADDRESS,
        google=fixed_access(uuid.uuid4(), TOKEN),
    )


def reply(to: str = "Anna <anna@example.com>", **extra: str) -> bytes:
    """A reply from the mailbox's address to Anna, Bob in Cc."""
    fields = {"From": ADDRESS, "To": to, "Cc": "bob@example.com", "Subject": "Re: Frage"}
    fields.update(extra)
    head = "".join(f"{name}: {value}\r\n" for name, value in fields.items())
    return f"{head}\r\nHallo zurueck\n".encode()
