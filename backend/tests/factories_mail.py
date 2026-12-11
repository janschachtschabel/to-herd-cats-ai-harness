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
from tests.support.imap_stub_box import Box, Mail
from tests.support.smtp_stub import SmtpStub

__all__ = [
    "PRIVATE_MAIL",
    "MailStubs",
    "PrivateMail",
    "_mail_stubs",
    "mail_access",
    "mail_egress",
    "mail_stubs",
    "private_mail",
]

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


@dataclass(frozen=True, slots=True)
class PrivateMail:
    """The one private mail every `test_private_path_<area>.py` of mail proves against
    (plan M11 Global Constraints; review M11 R12-4): its subject, sender and text, and
    `words`, every piece that must never reach a log, a metric, an error, an outbox or
    anyone it is not for. Each word holds letters, so no timestamp, id or hash can
    contain it by chance (a digit run could: the Task 16 wave's flaky checks)."""

    subject: str = "Kündigung Zeugnis Schmidt"
    sender: str = "geheim.absender@example.test"
    text: str = "Gehaltsangabe Quarzfalke Euro"
    attachment: str = "Abfindungsvertrag-Schmidt.pdf"

    @property
    def raw(self) -> bytes:
        return (
            f"From: Geheim <{self.sender}>\r\nTo: anna@example.test\r\n"
            f"Subject: {self.subject}\r\nMessage-ID: <geheim@example.test>\r\n"
            "Date: Sun, 1 Mar 2026 09:00:00 +0000\r\n"
            f"Content-Type: text/plain; charset=utf-8\r\n\r\n{self.text}\r\n"
        ).encode()

    @property
    def attached(self) -> bytes:
        """The same mail as text and one attachment named `attachment`."""
        head, text = self.raw.split(b"Content-Type:", 1)[0], self.text
        return (
            head
            + (
                'MIME-Version: 1.0\r\nContent-Type: multipart/mixed; boundary="g"\r\n\r\n'
                f"--g\r\nContent-Type: text/plain; charset=utf-8\r\n\r\n{text}\r\n--g\r\n"
                f"Content-Type: application/pdf\r\nContent-Disposition: attachment; "
                f'filename="{self.attachment}"\r\nContent-Transfer-Encoding: base64\r\n\r\n'
                "JVBERi0xLjQK\r\n--g--\r\n"
            ).encode()
        )

    @property
    def words(self) -> tuple[str, ...]:
        return (self.subject, self.sender, self.text, "Kündigung", "Quarzfalke", self.attachment)

    def put(self, box: Box) -> str:
        """Into an IMAP stub's inbox; its remote id."""
        return f"{box.validity}-{box.put(Mail(self.raw))}"


PRIVATE_MAIL = PrivateMail()


@pytest.fixture
def private_mail() -> PrivateMail:
    return PRIVATE_MAIL
