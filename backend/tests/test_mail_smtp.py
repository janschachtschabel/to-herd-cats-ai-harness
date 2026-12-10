"""Sending over SMTP and the sent copy over IMAP (plan M11 Task 9c, decision 15; review
focus 4) against the stubs: MAIL, RCPT for each recipient and DATA step by step, to
everyone or nobody; a refusal before the end of the text is `SendRefused`, a loss
after the text began `SendUnknown`; the copy only into a folder marked `\\Sent`."""

import pytest

from app.modules.mail.provider import MailFailed, SendRefused, SendUnknown
from app.modules.mail.wire.imap_provider import ImapProvider
from tests.factories_mail import USER, MailStubs, mail_access
from tests.mail_provider_contract import mail
from tests.support.mail_line_stub import MARKER

TO = ["ben@example.net", "carla@example.com"]
RAW = mail(1, body="Hallo\r\n.eine Zeile mit Punkt\r\n..zwei\r\nEnde")


def _commands(stubs: MailStubs) -> list[bytes]:
    """The SMTP verbs the stub read, without EHLO's name and AUTH's response."""
    return [
        line.split(b" ", 1)[0].split(b":", 1)[0].upper() for line in stubs.smtp["tls"].state.lines()
    ]


async def test_send_speaks_mail_rcpt_data_step_by_step(mail_egress: MailStubs) -> None:
    await ImapProvider().send(mail_access(mail_egress), RAW, TO, thread=None)
    stub = mail_egress.smtp["tls"].state
    assert _commands(mail_egress) == [
        b"EHLO",
        b"AUTH",
        b"MAIL",
        b"RCPT",
        b"RCPT",
        b"DATA",
        b"MESSAGE",
        b"QUIT",
    ]
    assert stub.lines()[2:5] == [
        f"MAIL FROM:<{USER}>".encode(),
        b"RCPT TO:<ben@example.net>",
        b"RCPT TO:<carla@example.com>",
    ]
    assert stub.messages == [(USER, TO, RAW)]


async def test_one_refused_recipient_sends_to_nobody(mail_egress: MailStubs) -> None:
    stub = mail_egress.smtp["tls"].state
    stub.refuse.add("carla@example.com")
    with pytest.raises(SendRefused) as refused:
        await ImapProvider().send(mail_access(mail_egress), RAW, TO, thread=None)
    assert refused.value.code == "mail.recipient_refused"
    assert _commands(mail_egress)[2:] == [b"MAIL", b"RCPT", b"RCPT", b"RSET", b"QUIT"]
    assert stub.messages == [] and stub.connections == 1


@pytest.mark.parametrize(
    ("verb", "reply", "code"),
    [
        (b"MAIL", b"550 5.7.1 not you", "mail.send_refused"),
        (b"MAIL", b"451 4.3.0 later", "mail.send_refused"),
        (b"DATA", b"554 5.5.1 no valid recipients", "mail.send_refused"),
        (b".", b"554 5.7.1 message refused as spam", "mail.send_refused"),
        (b".", b"452 4.3.1 out of space", "mail.send_refused"),
    ],
)
async def test_a_refusal_before_the_end_of_data_is_refused(
    mail_egress: MailStubs, verb: bytes, reply: bytes, code: str
) -> None:
    stub = mail_egress.smtp["tls"].state
    stub.replies[verb] = reply
    stub.modes.add("marker")
    with pytest.raises(SendRefused) as refused:
        await ImapProvider().send(mail_access(mail_egress), RAW, TO, thread=None)
    assert refused.value.code == code and MARKER not in str(refused.value)
    assert stub.messages == [] and stub.connections == 1


async def test_a_refused_sign_in_sends_nothing_and_says_why(mail_egress: MailStubs) -> None:
    with pytest.raises(SendRefused) as refused:
        await ImapProvider().send(mail_access(mail_egress, password="wrong"), RAW, TO, thread=None)
    assert refused.value.code == "mail.auth_failed"
    assert b"MAIL" not in _commands(mail_egress)


@pytest.mark.parametrize("mode", ["drop_after_data", "drop_in_data"])
async def test_a_connection_lost_after_data_is_unknown(mail_egress: MailStubs, mode: str) -> None:
    stub = mail_egress.smtp["tls"].state
    stub.modes.add(mode)
    with pytest.raises(SendUnknown) as unknown:
        await ImapProvider().send(mail_access(mail_egress), RAW + b"\r\n" * 10, TO, thread=None)
    assert unknown.value.code in {"mail.unreachable", "mail.protocol"}
    assert stub.connections == 1  # never sent again on its own


async def test_silence_after_data_is_unknown(mail_egress: MailStubs) -> None:
    """A command's timeout, and the call's end cutting the socket."""
    stub = mail_egress.smtp["tls"].state
    stub.modes.add("silent_after_data")
    for provider in (
        ImapProvider(command_seconds=0.3),
        ImapProvider(call_seconds=1.0, command_seconds=5.0),
    ):
        with pytest.raises(SendUnknown) as unknown:
            await provider.send(mail_access(mail_egress), RAW, TO, thread=None)
        assert unknown.value.code == "mail.timeout"
    assert stub.connections == 2 and stub.messages == []


async def test_an_accepted_mail_is_sent_whatever_the_goodbye(mail_egress: MailStubs) -> None:
    stub = mail_egress.smtp["tls"].state
    stub.modes.add("silent_quit")
    await ImapProvider(call_seconds=1.0, command_seconds=5.0).send(
        mail_access(mail_egress), RAW, TO, thread=None
    )
    assert stub.messages == [(USER, TO, RAW)]


@pytest.mark.parametrize(
    "recipients",
    [
        [],
        ["ben@example.net\r\nRCPT TO:<eve@example.org>"],
        ["ben@example.net>"],
        ["<ben@example.net>"],
        ["ben @example.net"],
        ["ben@example.net", "BEN@example.net"],
        ["jürgen@example.net"],
        ["no-at-sign"],
        [f"p{n}@example.net" for n in range(51)],
    ],
)
async def test_exactly_the_given_recipients_and_the_mailboxs_sender_reach_the_server(
    mail_egress: MailStubs, recipients: list[str]
) -> None:
    """Hostile or too many recipients, or a sender that is no plain address, reach no
    server; a good list reaches it exactly, from the mailbox's own address."""
    stub = mail_egress.smtp["tls"].state
    with pytest.raises(ValueError):
        await ImapProvider().send(mail_access(mail_egress), RAW, recipients, thread=None)
    for address in (None, "anna@example.test>", "=?utf-8?q?a?=@example.test"):
        with pytest.raises(ValueError):
            await ImapProvider().send(
                mail_access(mail_egress, address=address), RAW, TO, thread=None
            )
    with pytest.raises(ValueError):
        await ImapProvider().send(
            mail_access(mail_egress), RAW.replace(b"Hallo", b"Hall\xc3\xb6"), TO, thread=None
        )
    assert stub.connections == 0
    await ImapProvider().send(mail_access(mail_egress), RAW, ["ben@example.net"], thread=None)
    assert stub.messages == [(USER, ["ben@example.net"], RAW)]


async def test_the_sent_copy_goes_only_to_a_special_use_folder(mail_egress: MailStubs) -> None:
    stub = mail_egress.imap["tls"].state
    provider, access = ImapProvider(), mail_access(mail_egress)
    stub.folders = [
        b'(\\HasNoChildren) "/" INBOX',
        b'(\\HasNoChildren) "/" "Sent"',  # a name alone says nothing
        b'(\\HasNoChildren \\Sent) "/" "Gesendete \\"Objekte\\""',
        b'(\\Drafts) "/" Drafts',
    ]
    assert await provider.file_sent(access, RAW) is True
    assert stub.appended == [(b'Gesendete "Objekte"', b"(\\Seen)", RAW)]
    assert [c for c in stub.commands() if c.startswith((b"LIST", b"APPEND"))] == [
        b'LIST (SPECIAL-USE) "" "*"',
        b"APPEND {19}",
    ]
    assert not any(c.startswith((b"SELECT", b"STORE", b"EXPUNGE")) for c in stub.commands())


@pytest.mark.parametrize(
    ("modes", "folders"),
    [
        ({"no_special_use"}, None),
        (set(), [b'(\\HasNoChildren) "/" INBOX', b'(\\HasNoChildren) "/" "Sent"']),
        (set(), [b'(\\Noselect \\Sent) "/" "Sent"']),
    ],
)
async def test_without_a_sent_folder_there_is_no_copy(
    mail_egress: MailStubs, modes: set[str], folders: list[bytes] | None
) -> None:
    stub = mail_egress.imap["tls"].state
    stub.modes |= modes
    if folders is not None:
        stub.folders = folders
    assert await ImapProvider().file_sent(mail_access(mail_egress), RAW) is False
    assert stub.appended == [] and not any(c.startswith(b"APPEND") for c in stub.commands())


async def test_a_plain_list_serves_without_list_extended(mail_egress: MailStubs) -> None:
    stub = mail_egress.imap["tls"].state
    stub.modes.add("no_list_extended")
    assert await ImapProvider().file_sent(mail_access(mail_egress), RAW) is True
    assert b'LIST "" "*"' in stub.commands() and stub.appended[0][0] == b"Sent"


async def test_a_refused_copy_is_its_own_code(mail_egress: MailStubs) -> None:
    stub = mail_egress.imap["tls"].state
    stub.modes |= {"append_no", "marker"}
    with pytest.raises(MailFailed) as caught:
        await ImapProvider().file_sent(mail_access(mail_egress), RAW)
    assert caught.value.code == "mail.sent_copy_failed" and MARKER not in str(caught.value)


async def test_a_folder_listed_as_a_literal_is_named_back_as_it_came(
    mail_egress: MailStubs,
) -> None:
    """The name goes back as the bytes the server listed, as a literal (never quoted
    or re-encoded by us); a copy of a mail that is no 7-bit text reaches no server."""
    stub = mail_egress.imap["tls"].state
    stub.folders = [b'(\\Sent) "/" {12}\r\nSent "&AOQ-"']
    access = mail_access(mail_egress)
    with pytest.raises(ValueError):
        await ImapProvider().file_sent(access, RAW.replace(b"Hallo", b"Hall\xc3\xb6"))
    assert stub.connections == 0
    assert await ImapProvider().file_sent(access, RAW.replace(b"\r\n", b"\n")) is True
    assert stub.appended == [(b'Sent "&AOQ-"', b"(\\Seen)", RAW)]
    assert b"APPEND {12}" in stub.commands()


@pytest.mark.parametrize("starttls", [False, True])
async def test_capabilities_named_only_after_sign_in_count(
    mail_egress: MailStubs, starttls: bool
) -> None:
    """Dovecot and Gmail name SPECIAL-USE only to a signed-in client (review R9c-1):
    the capabilities are read again after the sign-in, on every 3.13 release."""
    security = "starttls" if starttls else "tls"
    stub = mail_egress.imap[security].state
    stub.modes.add("special_use_signed_in")
    access = mail_access(mail_egress, imap=security)
    assert await ImapProvider().file_sent(access, RAW) is True
    assert stub.appended[0][0] == b"Sent"
    signed_in = [c.split(b" ")[0] for c in stub.commands()].index(b"AUTHENTICATE")
    assert b"CAPABILITY" in stub.commands()[signed_in + 1 :]


async def test_capabilities_in_the_sign_in_answer_are_taken_as_told(
    mail_egress: MailStubs,
) -> None:
    stub = mail_egress.imap["tls"].state
    stub.modes.add("special_use_signed_in")
    stub.auth_reply = b"OK [CAPABILITY IMAP4rev1 SPECIAL-USE] signed in"
    assert await ImapProvider().file_sent(mail_access(mail_egress), RAW) is True
    commands = [c.split(b" ")[0] for c in stub.commands()]
    assert b"CAPABILITY" not in commands[commands.index(b"AUTHENTICATE") :]
    assert b'LIST "" "*"' in stub.commands()  # no LIST-EXTENDED in what it told
