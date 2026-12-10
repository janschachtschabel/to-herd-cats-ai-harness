"""Fixtures for mail (plan M11): the IMAP and SMTP stubs, one each with TLS from the
first byte and one each with STARTTLS (session-wide, reset per test), and
`mail_egress`: the TCP guard resolving the stubs' names to 127.0.0.1 (`private.test` to
a private address no stub listens on, `metadata.test` to the metadata address),
trusting the stubs' certificates, with `HERD_MAIL_ALLOWED_HOSTS` listing the stubs'
names (they listen on loopback and ephemeral ports) and `metadata.test`, whose answer
stays refused all the same."""

import ssl
from collections.abc import Iterator
from dataclasses import dataclass

import pytest
from pydantic import SecretStr

from app.core import egress
from app.core.config import get_settings
from app.core.egress import Network
from app.modules.mail.provider import Access, Endpoint, Security
from tests.support.imap_stub import ImapStub
from tests.support.smtp_stub import SmtpStub

__all__ = ["MailStubs", "_mail_stubs", "mail_access", "mail_egress", "mail_stubs"]

ADDRESSES = {
    "imap.test": "127.0.0.1",
    "smtp.test": "127.0.0.1",
    "other.test": "127.0.0.1",
    "wrong.test": "127.0.0.1",
    "private.test": "10.9.8.7",
    "metadata.test": "169.254.169.254",
}
LISTED = "imap.test,smtp.test,other.test,wrong.test,metadata.test"
USER = "anna@example.test"
PASSWORD = 'pa"ss wo\\rd ü'


async def resolve_mail_names(host: str, port: int) -> list[str]:
    found = ADDRESSES.get(host.rstrip(".").lower())
    if found is None:
        raise OSError("unknown name")
    return [found]


@dataclass
class MailStubs:
    imap: dict[str, ImapStub]
    smtp: dict[str, SmtpStub]

    def all(self) -> list[ImapStub | SmtpStub]:
        return [*self.imap.values(), *self.smtp.values()]

    def context(self) -> ssl.SSLContext:
        context = ssl.create_default_context()
        for stub in self.all():
            context.load_verify_locations(cafile=str(stub.cert_path))
        return context


@pytest.fixture(scope="session")
def _mail_stubs() -> Iterator[MailStubs]:
    stubs = MailStubs(
        imap={s: ImapStub(s).start() for s in ("tls", "starttls")},  # type: ignore[misc]
        smtp={s: SmtpStub(s).start() for s in ("tls", "starttls")},  # type: ignore[misc]
    )
    yield stubs
    for stub in stubs.all():
        stub.stop()


@pytest.fixture
def mail_stubs(_mail_stubs: MailStubs) -> Iterator[MailStubs]:
    for stub in _mail_stubs.all():
        stub.state.reset()
        stub.state.users[USER] = PASSWORD
    yield _mail_stubs
    for stub in _mail_stubs.all():
        stub.state.reset()


@pytest.fixture
def mail_egress(mail_stubs: MailStubs, monkeypatch: pytest.MonkeyPatch) -> MailStubs:
    network = Network(resolver=resolve_mail_names, ssl_context=mail_stubs.context())
    monkeypatch.setattr(egress, "_network", network)
    monkeypatch.setattr(get_settings(), "mail_allowed_hosts", LISTED)
    return mail_stubs


def mail_access(
    stubs: MailStubs,
    *,
    imap: Security = "tls",
    smtp: Security = "tls",
    imap_host: str = "imap.test",
    smtp_host: str = "smtp.test",
    password: str = PASSWORD,
    imap_port: int | None = None,
    smtp_port: int | None = None,
    address: str | None = USER,
) -> Access:
    return Access(
        kind="imap",
        username=USER,
        address=address,
        secret=SecretStr(password),
        imap=Endpoint(imap_host, imap_port or stubs.imap[imap].port, imap),
        smtp=Endpoint(smtp_host, smtp_port or stubs.smtp[smtp].port, smtp),
    )
