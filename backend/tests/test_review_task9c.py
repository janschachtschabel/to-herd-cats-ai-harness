"""Proofs for the review of M11 Task 9c (`.superpowers/sdd/m11/review-task-9c.md`):
each test fails on the reviewed head `14d222b` under the interpreter the lock picks
(3.13.14, CI's) and shows one finding. Nothing here fixes anything."""

import pytest

from app.modules.mail.mime_bounded import MailBusy
from app.modules.mail.provider import MailFailed, SendRefused, SendUnknown
from app.modules.mail.wire import pool
from app.modules.mail.wire.imap_provider import ImapProvider
from tests.factories_mail import MailStubs, mail_access
from tests.mail_provider_contract import mail
from tests.support.imap_stub import ImapStub

TO = ["ben@example.net", "carla@example.com"]
RAW = mail(1, body="Hallo")


# -- R9c-1: the sent folder is judged by the capabilities from before the sign-in ----------


async def test_r9c_1_a_server_naming_special_use_only_after_sign_in_gets_the_copy(
    mail_egress: MailStubs, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Dovecot, Cyrus and Gmail list SPECIAL-USE (and LIST-EXTENDED) only once a client
    signed in (RFC 3501 6.2: the capabilities may change with the sign-in).
    `imap_append.sent_folder` reads `client.capabilities`, which `imaplib` before
    3.13.18 fills at the greeting (and `BoundedIMAP4.starttls` after STARTTLS) and never
    after AUTHENTICATE: such a server is never asked, and no mail gets its sent copy.
    (3.13.18's `authenticate` re-reads them itself: there this passes.)"""
    stub = mail_egress.imap["tls"]

    def capabilities(self: ImapStub, secured: bool) -> bytes:
        signed_in = any(b" AUTHENTICATE " in line for line in self.state.lines())
        words = [b"IMAP4rev1", b"AUTH=PLAIN"]
        if signed_in:
            words = [b"IMAP4rev1", b"SPECIAL-USE", b"LIST-EXTENDED"]
        return b"* CAPABILITY " + b" ".join(words) + b"\r\n"

    monkeypatch.setattr(ImapStub, "_capabilities", capabilities)
    assert await ImapProvider().file_sent(mail_access(mail_egress), RAW) is True
    assert [name for name, _, _ in stub.state.appended] == [b"Sent"]


# -- R9c-2: an answer to the text that is no refusal counts as one --------------------------


@pytest.mark.parametrize("reply", [b"abc what", b"354 go on", b"150 hm", b"600 odd"])
async def test_r9c_2_an_answer_to_the_text_that_is_no_refusal_is_unknown(
    mail_egress: MailStubs, reply: bytes
) -> None:
    """Decision 15: `failed` only when surely nothing went out, i.e. the server
    *refused* (4xx, 5xx) before it confirmed the end of the text. `transmit` takes
    every answer that is not 2xx as a refusal: a line that is no reply at all (`smtplib`
    gives -1), a 1xx, a 3xx. The whole text had gone out by then; what the server did
    with it is unknown."""
    stub = mail_egress.smtp["tls"].state
    stub.replies[b"."] = reply
    with pytest.raises(MailFailed) as caught:
        await ImapProvider().send(mail_access(mail_egress), RAW, TO, thread=None)
    assert isinstance(caught.value, SendUnknown), (type(caught.value).__name__, caught.value.code)


# -- R9c-3: `send` raises something that is neither of its two outcomes ---------------------


async def test_r9c_3_a_full_pool_is_one_of_the_two_outcomes_of_a_send(
    mail_egress: MailStubs, monkeypatch: pytest.MonkeyPatch
) -> None:
    """`MailProvider.send`: "returns once the server took it, else `SendRefused`
    (surely nothing went out) or `SendUnknown`". With the wire's threads and queue
    full, `pool._admit` raises `MailBusy` (a `RateLimited`, no `MailFailed`), which
    `ImapProvider.send` lets through: Task 13, holding a draft marked `sending`, gets
    an error that is neither outcome although surely nothing went out."""
    monkeypatch.setattr(pool, "_admitted", pool.SIZE + pool.QUEUE)
    try:
        with pytest.raises((MailFailed, MailBusy)) as caught:
            await ImapProvider().send(mail_access(mail_egress), RAW, TO, thread=None)
    finally:
        monkeypatch.setattr(pool, "_admitted", 0)
    assert isinstance(caught.value, SendRefused), type(caught.value).__name__
    assert mail_egress.smtp["tls"].state.connections == 0
