"""What is new in the inbox over IMAP (plan M11 Task 9b, for Task 15b's intake):
after a UIDVALIDITY change or without a cursor only what arrived at or after the
floor, found by halving, never one FETCH per candidate."""

from datetime import timedelta

from app.modules.mail.wire.imap_provider import ImapProvider
from tests.factories_mail import MailStubs, mail_access
from tests.mail_provider_contract import START, mail
from tests.support.imap_stub_box import BASE, Mail


async def test_a_changed_uidvalidity_reads_only_since_the_floor(mail_egress: MailStubs) -> None:
    stub = mail_egress.imap["tls"]
    provider, access = ImapProvider(), mail_access(mail_egress)
    floor = START
    box = stub.state.box
    for minutes in (-120, -30, -1):  # before intake, also on the day before
        box.put(Mail(mail(minutes), floor + timedelta(minutes=minutes)))
    first = await provider.news(access, None, floor)
    assert first.items == []
    box.put(Mail(mail(5), floor + timedelta(minutes=5)))
    second = await provider.news(access, first.cursor, floor)
    assert [item.head.subject for item in second.items] == ["Mail 5"]

    renumbered = {uid + 100: m for uid, m in box.mails.items()}
    box.mails, box.validity = renumbered, 9
    box.put(Mail(mail(6), floor + timedelta(minutes=6)))
    reset = await provider.news(access, second.cursor, floor)
    assert reset.reset and [item.head.subject for item in reset.items] == ["Mail 5", "Mail 6"]
    assert reset.cursor.startswith("9-")
    again = await provider.news(access, reset.cursor, floor)
    assert again.items == [] and not again.reset


async def test_news_after_a_reset_finds_the_floor_by_halving(mail_egress: MailStubs) -> None:
    stub = mail_egress.imap["tls"]
    stub.state.box.counted = range(1, 30_001)  # arriving a second apart from BASE
    floor = BASE + timedelta(seconds=20_000)
    news = await ImapProvider().news(mail_access(mail_egress), None, floor)
    assert [item.head.subject for item in news.items[:2]] == ["Mail 20000", "Mail 20001"]
    assert len(news.items) == 50 and news.cursor == "7-20050" and not news.reset
    halvings = [
        c
        for c in [c[4:] for c in stub.state.commands() if c.startswith(b"UID FETCH ")]
        if c.endswith(b"(UID INTERNALDATE)")
    ]
    assert 0 < len(halvings) <= 16  # log2(30,000) rounded up, never one per candidate
    assert [c[4:] for c in stub.state.commands() if c.startswith(b"UID SEARCH ")] == [
        b"SEARCH SINCE 31-Dec-2025"
    ]
