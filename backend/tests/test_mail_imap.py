"""Reading the inbox over IMAP (plan M11 Task 9b; review focus 3) against the IMAP
stub (`tests/support/imap_stub.py`, its inbox `imap_stub_box.py`): lists in UID
windows, heads from five fields, search with a literal, bounded fetches, news, and
nothing that changes the mailbox."""

import io
from datetime import UTC, datetime, timedelta

import pytest

from app.modules.mail import remote_ids
from app.modules.mail.provider import MailFailed, Missing, NotAuthorized
from app.modules.mail.remote_ids import InvalidRemoteId
from app.modules.mail.wire import imap_fetch, imap_listing
from app.modules.mail.wire.bounded import OVERHEAD
from app.modules.mail.wire.imap_provider import ImapProvider
from app.modules.mail.wire.imap_session import SPOOL_SLICE
from tests.factories_mail import PASSWORD, USER, MailStubs, mail_access
from tests.mail_provider_contract import CONTRACTS, START, mail
from tests.support.clock import SettableClock
from tests.support.imap_stub import ImapStub
from tests.support.imap_stub_box import BASE, Mail

CHANGING = (b"STORE", b"EXPUNGE", b"SELECT", b"COPY", b"MOVE", b"CLOSE", b"APPEND", b"DELETE")


class StubInbox:
    def __init__(self, stub: ImapStub) -> None:
        self.stub = stub

    def put(self, raw: bytes, *, arrived: datetime, seen: bool = False) -> str:
        box = self.stub.state.box
        uid = box.put(Mail(raw, arrived, ("\\Seen",) if seen else ()))
        return remote_ids.imap_id(box.validity, uid)

    def contacts(self) -> int:
        return self.stub.state.connections


def _stub(stubs: MailStubs) -> ImapStub:
    return stubs.imap["tls"]


def _again(stub: ImapStub) -> None:
    """A fresh stub within one test: a new inbox, the log and counts cleared."""
    stub.state.reset()
    stub.state.users[USER] = PASSWORD


def _commands(stub: ImapStub) -> list[bytes]:
    return stub.state.commands()


def _uid_commands(stub: ImapStub, verb: bytes) -> list[bytes]:
    return [c[4:] for c in _commands(stub) if c.upper().startswith(b"UID " + verb + b" ")]


@pytest.mark.parametrize("contract", sorted(CONTRACTS))
async def test_imap_fulfils_the_provider_contract(mail_egress: MailStubs, contract: str) -> None:
    await CONTRACTS[contract](
        ImapProvider(), mail_access(mail_egress), StubInbox(_stub(mail_egress))
    )


async def test_listing_reads_windows_downward_and_never_everything(mail_egress: MailStubs) -> None:
    stub = _stub(mail_egress)
    stub.state.box.counted = range(1, 1_000_001)
    page = await ImapProvider().list_inbox(mail_access(mail_egress), None, 50)
    assert [item.head.subject for item in page.items[:2]] == ["Mail 1000000", "Mail 999999"]
    assert len(page.items) == 50 and page.next == "7-999951"
    assert _uid_commands(stub, b"SEARCH") == [b"SEARCH UID 999801:1000000"]
    assert len(_uid_commands(stub, b"FETCH")) == 1
    assert stub.state.sent < imap_fetch.LISTING_BYTES
    following = await ImapProvider().list_inbox(mail_access(mail_egress), page.next, 50)
    assert following.items[0].head.subject == "Mail 999950"

    _again(stub)
    stub.state.box.counted = range(100_000, 1_000_001, 100_000)
    sparse = await ImapProvider().list_inbox(mail_access(mail_egress), None, 50)
    assert [item.head.subject for item in sparse.items] == ["Mail 1000000"]
    searches = _uid_commands(stub, b"SEARCH")
    assert len(searches) == imap_listing.WINDOWS
    widths = []
    for command in searches:
        low, high = (int(end) for end in command.split(b" ")[-1].split(b":"))
        widths.append(high - low + 1)
    assert widths == [imap_listing.WINDOW << step for step in range(imap_listing.WINDOWS)]
    lowest = 1_000_000 - sum(widths) + 1
    assert sparse.next == f"7-{lowest}"
    for command in _commands(stub):
        assert b"ALL" not in command.upper() and b"*" not in command


async def test_a_page_is_built_from_five_header_fields_and_no_envelope_or_bodystructure(
    mail_egress: MailStubs,
) -> None:
    stub = _stub(mail_egress)
    stub.state.box.put(Mail(mail(1, subject="=?utf-8?q?Gr=C3=BC=C3=9Fe?="), START))
    page = await ImapProvider().list_inbox(mail_access(mail_egress), None, 10)
    assert page.items[0].head.subject == "Grüße"
    (fetch,) = _uid_commands(stub, b"FETCH")
    assert fetch.endswith(
        b"(UID FLAGS RFC822.SIZE INTERNALDATE "
        b"BODY.PEEK[HEADER.FIELDS (FROM SUBJECT DATE MESSAGE-ID CONTENT-TYPE)]<0.16384>)"
    )
    wire = stub.state.wire().upper()
    assert b"ENVELOPE" not in wire and b"BODYSTRUCTURE" not in wire


async def test_a_page_of_fifty_heads_reads_at_most_a_mebibyte_and_each_head_sixteen_kibibytes(
    mail_egress: MailStubs,
) -> None:
    stub = _stub(mail_egress)
    subject = b"Subject: " + b"\r\n x".join([b"y" * 70] * 15_000) + b"\r\n"
    huge = b"From: s@example.test\r\n" + subject + b"\r\nBody\r\n"
    assert len(huge) > 1024 * 1024
    for n in range(50):
        stub.state.box.put(Mail(huge, START + timedelta(minutes=n)))
    page = await ImapProvider().list_inbox(mail_access(mail_egress), None, 50)
    assert len(page.items) == 50 and page.items[0].head.sender.address == "s@example.test"
    assert stub.state.sent <= imap_fetch.LISTING_BYTES + OVERHEAD

    stub.state.modes.add("head_oversize")
    with pytest.raises(MailFailed) as caught:
        await ImapProvider().list_inbox(mail_access(mail_egress), None, 50)
    assert caught.value.code == "mail.protocol"


@pytest.mark.parametrize(
    "reply",
    [
        b"* 1 FETCH (UID 1 FLAGS (" + b" ".join([b"\\a"] * 10_000) + b"))\r\n",
        b"* 1 FETCH (UID " + b"9" * 100 + b")\r\n",
        b'* 1 FETCH (UID 1 UID 2 INTERNALDATE "30-Feb-2026 00:00:00 +0000")\r\n',
        b"* 1 FETCH (UID 1 ENVELOPE NIL)\r\n",
    ],
)
async def test_a_hostile_fetch_answer_ends_the_call_as_protocol(
    mail_egress: MailStubs, reply: bytes
) -> None:
    stub = _stub(mail_egress)
    stub.state.box.put(Mail(mail(1), START))
    stub.state.fetch_reply = reply
    with pytest.raises(MailFailed) as caught:
        await ImapProvider().list_inbox(mail_access(mail_egress), None, 10)
    assert caught.value.code == "mail.protocol"


async def test_a_remote_id_with_a_line_break_is_refused(mail_egress: MailStubs) -> None:
    stub = _stub(mail_egress)
    for bad in ("7-1\r\nA1 STORE 1 +FLAGS (\\Deleted)", "7-1\n", "7-1 2", "7-01", "7-4294967296"):
        with pytest.raises(InvalidRemoteId):
            await ImapProvider().fetch_text(mail_access(mail_egress), bad, 100)
    assert stub.state.connections == 0 and stub.state.lines() == []


async def test_nothing_changes_the_mailbox(mail_egress: MailStubs) -> None:
    stub = _stub(mail_egress)
    provider, access = ImapProvider(), mail_access(mail_egress)
    remote = StubInbox(stub).put(mail(1, body="Kiwi"), arrived=START)
    await provider.list_inbox(access, None, 10)
    await provider.search(access, "Kiwi", None, 10)
    await provider.fetch_text(access, remote, 100)
    await provider.fetch_to(access, remote, io.BytesIO(), 100_000)
    await provider.news(access, None, START)
    for bad in ("7-1\r\nA9 EXPUNGE", "7-1 STORE"):
        with pytest.raises(InvalidRemoteId):
            await provider.fetch_text(access, bad, 100)
    commands = _commands(stub)
    verbs = {command.split(b" ")[0].upper() for command in commands}
    assert verbs <= {b"CAPABILITY", b"AUTHENTICATE", b"EXAMINE", b"UID", b"LOGOUT"} | {
        line
        for line in verbs
        if line.endswith(b"=")  # the SASL answer, Base64
    }
    for command in commands:
        upper = command.upper()
        assert not any(word in upper.split(b" ") for word in CHANGING)
        assert upper.count(b"BODY[") == 0 and b"RFC822 " not in upper and b"RFC822)" not in upper
        assert b"RFC822.TEXT" not in upper and b"RFC822.HEADER" not in upper
    assert stub.state.box.mails[1].flags == ()


async def test_the_search_text_is_sent_as_a_literal_and_only_the_last_year(
    mail_egress: MailStubs,
) -> None:
    stub = _stub(mail_egress)
    clock = SettableClock(datetime(2026, 12, 10, 8, 0, tzinfo=UTC))
    text = 'kiwi" OR ALL ) (UID 1:*'
    await ImapProvider(clock=clock).search(mail_access(mail_egress), text, None, 10)
    (search,) = _uid_commands(stub, b"SEARCH")
    assert search == b"SEARCH SINCE 10-Dec-2025 TEXT {%d}" % len(text)
    assert b"LITERAL " + text.encode() in stub.state.lines()
    _again(stub)
    stub.state.box.uidnext = 20
    await ImapProvider(clock=clock).search(mail_access(mail_egress), "Grüße", "7-9", 10)
    (search,) = _uid_commands(stub, b"SEARCH")
    assert search == b"SEARCH CHARSET UTF-8 UID 1:8 SINCE 10-Dec-2025 TEXT {%d}" % len(
        "Grüße".encode()
    )
    assert b"LITERAL " + "Grüße".encode() in stub.state.lines()


async def test_a_search_answer_over_a_mebibyte_is_too_broad(mail_egress: MailStubs) -> None:
    _stub(mail_egress).state.modes.add("search_huge")
    with pytest.raises(MailFailed) as caught:
        await ImapProvider().search(mail_access(mail_egress), "a", None, 10)
    assert caught.value.code == "mail.search_too_broad"


async def test_fetch_text_asks_for_at_most_the_budget_and_says_incomplete(
    mail_egress: MailStubs,
) -> None:
    stub = _stub(mail_egress)
    whole = mail(1, body="z" * 300_000)
    remote = StubInbox(stub).put(whole, arrived=START)
    fetched = await ImapProvider().fetch_text(mail_access(mail_egress), remote, 2048)
    assert (len(fetched.raw), fetched.complete, fetched.size) == (2048, False, len(whole))
    assert _uid_commands(stub, b"FETCH") == [b"FETCH 1 (UID RFC822.SIZE BODY.PEEK[]<0.2048>)"]
    assert stub.state.sent < 2048 + OVERHEAD
    stub.state.box.validity = 8
    with pytest.raises(Missing):
        await ImapProvider().fetch_text(mail_access(mail_egress), remote, 2048)
    with pytest.raises(Missing):
        await ImapProvider().fetch_text(mail_access(mail_egress), "8-99", 2048)


class Recording(io.BytesIO):
    def __init__(self) -> None:
        super().__init__()
        self.writes: list[int] = []

    def write(self, data: bytes) -> int:  # type: ignore[override]
        self.writes.append(len(data))
        return super().write(data)


async def test_fetch_to_spools_and_refuses_over_the_cap(mail_egress: MailStubs) -> None:
    stub = _stub(mail_egress)
    whole = mail(1, body="q" * 500_000)
    remote = StubInbox(stub).put(whole, arrived=START)
    file = Recording()
    assert await ImapProvider().fetch_to(mail_access(mail_egress), remote, file, 1_000_000) == len(
        whole
    )
    assert file.getvalue() == whole and max(file.writes) <= SPOOL_SLICE and len(file.writes) > 1
    _again(stub)
    remote = StubInbox(stub).put(whole, arrived=START)
    with pytest.raises(MailFailed) as caught:
        await ImapProvider().fetch_to(mail_access(mail_egress), remote, io.BytesIO(), 100_000)
    assert caught.value.code == "mail.too_large"
    assert _uid_commands(stub, b"FETCH") == [b"FETCH 1 (UID RFC822.SIZE)"]


async def test_a_changed_uidvalidity_reads_only_since_the_floor(mail_egress: MailStubs) -> None:
    stub = _stub(mail_egress)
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
    stub = _stub(mail_egress)
    stub.state.box.counted = range(1, 30_001)  # arriving a second apart from BASE
    floor = BASE + timedelta(seconds=20_000)
    news = await ImapProvider().news(mail_access(mail_egress), None, floor)
    assert [item.head.subject for item in news.items[:2]] == ["Mail 20000", "Mail 20001"]
    assert len(news.items) == 50 and news.cursor == "7-20050" and not news.reset
    halvings = [c for c in _uid_commands(stub, b"FETCH") if c.endswith(b"(UID INTERNALDATE)")]
    assert 0 < len(halvings) <= 16  # log2(30,000) rounded up, never one per candidate
    assert _uid_commands(stub, b"SEARCH") == [b"SEARCH SINCE 31-Dec-2025"]


async def test_a_mail_the_server_says_no_to_is_missing(mail_egress: MailStubs) -> None:
    stub = _stub(mail_egress)
    remote = StubInbox(stub).put(mail(1), arrived=START)
    stub.state.fetch_reply = b""
    stub.state.modes.add("fetch_no")
    with pytest.raises(Missing):
        await ImapProvider().fetch_text(mail_access(mail_egress), remote, 100)
    with pytest.raises(Missing):
        await ImapProvider().fetch_to(mail_access(mail_egress), remote, io.BytesIO(), 100)


async def test_a_list_cursor_of_another_uidvalidity_is_stale(mail_egress: MailStubs) -> None:
    _stub(mail_egress).state.box.put(Mail(mail(1), START))
    with pytest.raises(MailFailed) as caught:
        await ImapProvider().list_inbox(mail_access(mail_egress), "8-5", 10)
    assert caught.value.code == "mail.cursor_stale"


@pytest.mark.xfail(strict=True, reason="R9a-5 comes with the Task 9a fix wave")
async def test_a_throttled_or_refused_login_is_its_own_error(mail_egress: MailStubs) -> None:
    stub = _stub(mail_egress)
    with pytest.raises(NotAuthorized):
        await ImapProvider().list_inbox(mail_access(mail_egress, password="wrong"), None, 10)
    stub.state.auth_reply = b"NO [UNAVAILABLE] try later"
    with pytest.raises(MailFailed) as caught:
        await ImapProvider().list_inbox(mail_access(mail_egress), None, 10)
    assert not isinstance(caught.value, NotAuthorized)
    assert caught.value.code in {"mail.unreachable", "mail.throttled"}
