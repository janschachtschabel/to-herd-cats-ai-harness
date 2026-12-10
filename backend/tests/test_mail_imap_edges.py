"""Edges of reading over IMAP (plan M11 Task 9b, its review's fix wave R9b-1, R9b-4,
R9b-8): a mail at the byte budget, a server's estimated size, limits judged before
anything is dialled, an unsolicited FLAGS answer."""

import io

import pytest

from app.modules.mail.provider import MailFailed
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


async def test_limits_are_judged_before_anything_is_dialled(mail_egress: MailStubs) -> None:
    """Review R9b-8: a page's limit and the bytes asked for, like ids and cursors."""
    stub = mail_egress.imap["tls"]
    provider, access = ImapProvider(), mail_access(mail_egress)
    for limit in (0, 51, -1):
        with pytest.raises(ValueError):
            await provider.list_inbox(access, None, limit)
        with pytest.raises(ValueError):
            await provider.search(access, "a", None, limit)
    for max_bytes in (0, -5):
        with pytest.raises(ValueError):
            await provider.fetch_text(access, "7-1", max_bytes)
        with pytest.raises(ValueError):
            await provider.fetch_to(access, "7-1", io.BytesIO(), max_bytes)
    assert stub.state.connections == 0


async def test_an_unsolicited_flag_change_of_the_mail_is_no_second_answer(
    mail_egress: MailStubs,
) -> None:
    """Review R9b-8: another session changing flags meanwhile adds `FETCH (UID n FLAGS
    …)` for the same UID; any other second entry stays `mail.protocol`."""
    stub = mail_egress.imap["tls"]
    whole = mail(1)
    stub.state.box.put(Mail(whole, START))
    flags = b"* 1 FETCH (UID 1 FLAGS (\\Seen))\r\n"
    stub.state.fetch_reply = flags + b"* 1 FETCH (UID 1 RFC822.SIZE %d)\r\n" % len(whole) + flags
    with pytest.raises(MailFailed) as caught:  # the size, then the body: no body here
        await ImapProvider().fetch_to(mail_access(mail_egress), "7-1", io.BytesIO(), 10)
    assert caught.value.code == "mail.too_large"
    stub.state.fetch_reply = (
        flags
        + b"* 1 FETCH (UID 1 RFC822.SIZE %d BODY[]<0> {%d}\r\n" % (len(whole), len(whole))
        + whole
        + b")\r\n"
    )
    fetched = await ImapProvider().fetch_text(mail_access(mail_egress), "7-1", 100_000)
    assert fetched.raw == whole
    stub.state.fetch_reply = flags.replace(b"FLAGS (\\Seen)", b"RFC822.SIZE 5") * 2
    with pytest.raises(MailFailed) as caught:
        await ImapProvider().fetch_to(mail_access(mail_egress), "7-1", io.BytesIO(), 10)
    assert caught.value.code == "mail.protocol"
