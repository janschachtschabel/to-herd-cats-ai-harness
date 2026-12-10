"""Edges of reading over IMAP (plan M11 Task 9b, its review's fix wave R9b-1, R9b-4,
R9b-8): a mail at the byte budget, a server's estimated size, limits judged before
anything is dialled, an unsolicited FLAGS answer."""

import io

import pytest

from app.modules.mail.wire.imap_provider import ImapProvider
from tests.factories_mail import MailStubs, mail_access
from tests.mail_provider_contract import START, mail
from tests.support.imap_stub_box import Mail

TEXT_BUDGET = 2 * 1024 * 1024  # HERD_MAIL_TEXT_FETCH_BYTES' default (Task 12)


def _sized(size: int) -> bytes:
    head = mail(1, body="")
    return head + b"y" * (size - len(head))


async def test_a_mail_of_exactly_the_text_budget_reads_whole(mail_egress: MailStubs) -> None:
    whole = _sized(TEXT_BUDGET)
    uid = mail_egress.imap["tls"].state.box.put(Mail(whole, START))
    fetched = await ImapProvider().fetch_text(mail_access(mail_egress), f"7-{uid}", TEXT_BUDGET)
    assert (fetched.raw, fetched.complete, fetched.size) == (whole, True, TEXT_BUDGET)


async def test_a_mail_one_byte_over_the_text_budget_reads_cut(mail_egress: MailStubs) -> None:
    whole = _sized(TEXT_BUDGET + 1)
    uid = mail_egress.imap["tls"].state.box.put(Mail(whole, START))
    fetched = await ImapProvider().fetch_text(mail_access(mail_egress), f"7-{uid}", TEXT_BUDGET)
    assert (fetched.raw, fetched.complete) == (whole[:TEXT_BUDGET], False)


@pytest.mark.parametrize("below", [0, 1, 4096])
async def test_a_mail_at_the_spool_cap_is_spooled_whole(mail_egress: MailStubs, below: int) -> None:
    cap = 1_000_000
    whole = _sized(cap - below)
    uid = mail_egress.imap["tls"].state.box.put(Mail(whole, START))
    file = io.BytesIO()
    assert await ImapProvider().fetch_to(mail_access(mail_egress), f"7-{uid}", file, cap) == len(
        whole
    )
    assert file.getvalue() == whole


async def test_fewer_bytes_than_asked_are_the_whole_mail(mail_egress: MailStubs) -> None:
    """RFC822.SIZE is only an estimate on some servers (review R9b-4)."""
    stub = mail_egress.imap["tls"]
    whole = mail(1)
    stub.state.box.put(Mail(whole, START))
    for said in (len(whole) - 20, len(whole) + 37):
        stub.state.fetch_reply = (
            b"* 1 FETCH (UID 1 RFC822.SIZE %d BODY[]<0> {%d}\r\n" % (said, len(whole))
            + whole
            + b")\r\n"
        )
        fetched = await ImapProvider().fetch_text(mail_access(mail_egress), "7-1", 100_000)
        assert (fetched.raw, fetched.complete) == (whole, True)
    stub.state.fetch_reply = (
        b"* 1 FETCH (UID 1 RFC822.SIZE %d BODY[]<0> {100}\r\n" % (len(whole) + 37)
        + whole[:100]
        + b")\r\n"
    )
    fetched = await ImapProvider().fetch_text(mail_access(mail_egress), "7-1", 100)
    assert fetched.complete is False
