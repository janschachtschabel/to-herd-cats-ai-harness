"""What is new in the inbox over IMAP (plan M11 Task 9b, for Task 15b's intake):
after a UIDVALIDITY change or without a cursor only what arrived at or after the
floor, found by SEARCH SINCE over UID windows downward (review R9b-2, R9b-6), never
one FETCH per candidate."""

from datetime import datetime, timedelta

import pytest

from app.modules.mail import remote_ids
from app.modules.mail.provider import Access, MailFailed, News
from app.modules.mail.remote_ids import InvalidCursor
from app.modules.mail.wire import imap_news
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


async def _all_news(provider: ImapProvider, access: Access, floor: datetime) -> list[News]:
    pages = [await provider.news(access, None, floor)]
    while remote_ids.imap_news_cursor(pages[-1].cursor).below is not None:
        pages.append(await provider.news(access, pages[-1].cursor, floor))
        assert len(pages) < 100
    return pages


async def test_a_reset_finds_every_mail_since_the_floor_page_by_page(
    mail_egress: MailStubs,
) -> None:
    """Review R9b-2: SEARCH SINCE over windows downward, each mail judged by its own
    arrival, never one FETCH per candidate; the pages go on where they stopped."""
    stub = mail_egress.imap["tls"]
    stub.state.box.counted = range(1, 1_501)  # arriving a second apart from BASE
    floor = BASE + timedelta(seconds=1_000)
    provider, access = ImapProvider(), mail_access(mail_egress)
    pages = await _all_news(provider, access, floor)
    given = [item.head.subject for page in pages for item in page.items]
    assert sorted(given) == sorted(f"Mail {uid}" for uid in range(1_000, 1_501))
    assert len(given) == len(set(given))
    assert [item.head.subject for item in pages[0].items][:2] == ["Mail 1451", "Mail 1452"]
    assert all(len(page.items) <= 50 and not page.reset for page in pages)
    fetches = [c for c in stub.state.commands() if c.startswith(b"UID FETCH ")]
    assert len(fetches) == len(pages) and all(b"INTERNALDATE)" not in c for c in fetches)
    searches = [c for c in stub.state.commands() if c.startswith(b"UID SEARCH ")]
    assert all(c.endswith(b" SINCE 31-Dec-2025") and b"*" not in c for c in searches)
    assert pages[-1].cursor == "7-1501"
    stub.state.box.put(Mail(mail(9), floor + timedelta(days=1)))
    onward = await provider.news(access, pages[-1].cursor, floor)
    assert [item.remote_id for item in onward.items] == ["7-1501"]


async def test_a_mail_moved_back_with_an_old_arrival_hides_no_newer_one(
    mail_egress: MailStubs,
) -> None:
    """Rulings R9b-2: a mail moved back into the inbox with an old date under a high
    UID, and newer mails below it: none is lost."""
    stub = mail_egress.imap["tls"]
    box = stub.state.box
    floor = START
    newer = [box.put(Mail(mail(n), floor + timedelta(minutes=n))) for n in range(1, 4)]
    box.put(Mail(mail(9, subject="Moved back"), floor - timedelta(days=40)))
    box.put(Mail(mail(10, subject="Moved back too"), floor - timedelta(hours=3)))
    news = await ImapProvider().news(mail_access(mail_egress), None, floor)
    assert [item.remote_id for item in news.items] == [f"7-{uid}" for uid in newer]
    assert news.cursor == "7-6"


async def test_a_reset_over_a_million_uids_is_bounded_per_call(mail_egress: MailStubs) -> None:
    """Review R9b-6: the answers are bounded by their windows, a call by its windows;
    a sparse inbox is walked down in a few calls, never with an open range."""
    stub = mail_egress.imap["tls"]
    stub.state.box.counted = range(1, 1_000_001)
    floor = BASE + timedelta(days=30)  # every mail arrived before it
    provider, access = ImapProvider(), mail_access(mail_egress)
    first = await provider.news(access, None, floor)
    assert first.items == [] and first.cursor == f"7-1000001-{1_000_001 - 255_800}"
    searches = [c[4:] for c in stub.state.commands() if c.startswith(b"UID SEARCH ")]
    assert len(searches) == imap_news.RESET_WINDOWS
    assert searches[0] == b"SEARCH UID 999801:1000000 SINCE 30-Jan-2026"
    assert stub.state.sent < imap_news.NEWS_BYTES
    pages = [first]
    while remote_ids.imap_news_cursor(pages[-1].cursor).below is not None:
        pages.append(await provider.news(access, pages[-1].cursor, floor))
    assert len(pages) == 4 and pages[-1].cursor == "7-1000001"


async def test_a_reset_window_answering_beyond_its_uids_is_a_protocol_error(
    mail_egress: MailStubs,
) -> None:
    stub = mail_egress.imap["tls"]
    stub.state.box.put(Mail(mail(1), START))
    stub.state.modes.add("search_huge")
    with pytest.raises(MailFailed) as caught:
        await ImapProvider().news(mail_access(mail_egress), None, START)
    assert caught.value.code == "mail.protocol"


@pytest.mark.parametrize("cursor", ["7-5-1", "7-5-6", "7-5-0", "7-05-2", "7-5-2-1", "7-5-"])
async def test_a_malformed_news_cursor_reaches_no_server(
    mail_egress: MailStubs, cursor: str
) -> None:
    stub = mail_egress.imap["tls"]
    with pytest.raises(InvalidCursor):
        await ImapProvider().news(mail_access(mail_egress), cursor, START)
    assert stub.state.connections == 0
