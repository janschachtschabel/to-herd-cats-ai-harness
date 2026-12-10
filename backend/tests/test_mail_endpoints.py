"""A mailbox's servers as a person types them (plan M11 task 11, decision 14): one
spelling per host (IDNA, lower case, no trailing dot, at most 253 characters), only the
role's mail ports unless the operator lists the host, and the origin its password is
kept for."""

import pytest

from app.core.config import get_settings
from app.core.errors import ValidationFailed
from app.modules.mail import endpoints
from app.modules.mail.provider import Endpoint


def _code(host: str, port: int, role: endpoints.Role = "imap") -> str:
    with pytest.raises(ValidationFailed) as caught:
        endpoints.normalise(host, port, "tls", role)
    return caught.value.code


def test_a_host_has_one_spelling() -> None:
    assert endpoints.normalise("IMAP.Example.COM.", 993, "tls", "imap") == Endpoint(
        "imap.example.com", 993, "tls"
    )
    assert endpoints.normalise(" bücher.example ", 587, "starttls", "smtp") == Endpoint(
        "xn--bcher-kva.example", 587, "starttls"
    )
    assert endpoints.normalise("[2001:DB8::1]", 993, "tls", "imap").host == "[2001:db8::1]"
    assert endpoints.normalise("2001:db8::1", 993, "tls", "imap").host == "[2001:db8::1]"
    assert endpoints.normalise("192.0.2.1", 993, "tls", "imap").host == "192.0.2.1"


@pytest.mark.parametrize(
    "host",
    [
        "",
        "a" * 254,
        "imap.example.com/x",
        "user@imap.example.com",
        "imap example.com",
        "imap.example.com\r\nX",
        "imap.example.com:993",
        "-bad.example",
        "127.1",
        "fe80::1%eth0",
        "[::1",
    ],
)
def test_anything_else_is_no_host(host: str) -> None:
    assert _code(host, 993) == "mailbox.host_invalid"


def test_only_the_roles_mail_ports_unless_the_host_is_listed(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    assert endpoints.normalise("imap.example.com", 143, "starttls", "imap").port == 143
    assert endpoints.normalise("smtp.example.com", 465, "tls", "smtp").port == 465
    assert _code("imap.example.com", 465, "imap") == "mailbox.port_refused"
    assert _code("smtp.example.com", 993, "smtp") == "mailbox.port_refused"
    assert _code("imap.example.com", 1993) == "mailbox.port_refused"
    assert _code("imap.example.com", 0) == "mailbox.port_refused"
    assert _code("imap.example.com", 70000) == "mailbox.port_refused"
    monkeypatch.setattr(get_settings(), "mail_allowed_hosts", "mail.intern.example,10.0.0.0/8")
    assert endpoints.normalise("Mail.Intern.Example", 1993, "tls", "imap").port == 1993
    assert endpoints.normalise("10.1.2.3", 2525, "starttls", "smtp").port == 2525
    assert _code("mail.intern.example", 0) == "mailbox.port_refused"
    assert _code("other.example", 1993) == "mailbox.port_refused"


def test_the_origin_names_the_servers_scheme_host_and_port() -> None:
    assert endpoints.origin(Endpoint("imap.example.com", 993, "tls")) == (
        "imaps://imap.example.com:993"
    )
    assert endpoints.origin(Endpoint("imap.example.com", 143, "starttls")) == (
        "imap://imap.example.com:143"
    )
    assert endpoints.origin(Endpoint("[2001:db8::1]", 993, "tls")) == "imaps://[2001:db8::1]:993"


def test_googles_hosts_file_sent_mail_themselves() -> None:
    assert endpoints.files_sent_itself("smtp.gmail.com")
    assert endpoints.files_sent_itself("smtp.googlemail.com")
    assert not endpoints.files_sent_itself("smtp.example.com")
    assert not endpoints.files_sent_itself("notgmail.com")
