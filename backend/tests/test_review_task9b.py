"""Review of M11 Task 9b (IMAP lesen): proofs of the findings in
`.superpowers/sdd/m11/review-task-9b.md`. Each test states what should hold and
fails on the reviewed code."""

import io
from datetime import UTC, datetime, timedelta

import pytest

from app.modules.mail.wire import imap_lines
from app.modules.mail.wire.imap_provider import ImapProvider
from tests.factories_mail import MailStubs, mail_access
from tests.mail_provider_contract import START, mail
from tests.support.imap_stub_box import Mail

pytest_plugins: list[str] = []


@pytest.mark.parametrize("budget", [8 * 1024, 100_000, 2 * 1024 * 1024])
async def test_r9b_1_a_mail_larger_than_the_text_budget_is_read_up_to_it(
    mail_egress: MailStubs, budget: int
) -> None:
    """R9b-1: `BoundedIMAP4.read` compares the announced literal with the bytes the
    phase has left, but the buffered reader has already taken (and counted) the
    literal's first bytes with the FETCH line: a literal of exactly the budget is
    then "larger than what is left" and the call ends as `mail.protocol`."""
    stub = mail_egress.imap["tls"]
    whole = mail(1, body="z" * (budget + 50_000))
    uid = stub.state.box.put(Mail(whole, START))
    fetched = await ImapProvider().fetch_text(mail_access(mail_egress), f"7-{uid}", budget)
    assert (len(fetched.raw), fetched.complete) == (budget, False)


async def test_r9b_1_a_mail_of_exactly_the_cap_is_spooled(mail_egress: MailStubs) -> None:
    """R9b-1, the spool: a mail whose size is the cap (or up to 4 KiB below it)."""
    stub = mail_egress.imap["tls"]
    whole = mail(1, body="q" * 300_000)
    uid = stub.state.box.put(Mail(whole, START))
    file = io.BytesIO()
    written = await ImapProvider().fetch_to(mail_access(mail_egress), f"7-{uid}", file, len(whole))
    assert written == len(whole) and file.getvalue() == whole


async def test_r9b_2_a_reset_loses_no_mail_when_arrival_does_not_rise_with_the_uid(
    mail_egress: MailStubs,
) -> None:
    """R9b-2: the reset's halving takes INTERNALDATE to rise with the UID. A mail moved
    (back) into the inbox keeps its old arrival under a new, higher UID: the halving
    lands on it, skips everything below, and a mail that arrived after the floor is
    never given (the cursor goes past it)."""
    stub = mail_egress.imap["tls"]
    floor = START
    box = stub.state.box
    new = box.put(Mail(mail(1, subject="Arrived after the floor"), floor + timedelta(hours=1)))
    box.put(Mail(mail(2, subject="Moved back, arrived before"), floor - timedelta(hours=2)))
    news = await ImapProvider().news(mail_access(mail_egress), None, floor)
    assert [item.remote_id for item in news.items] == [f"7-{new}"]


def test_r9b_3_an_arrival_the_reader_accepts_can_be_told_in_utc() -> None:
    """R9b-3: `fetch_prefix` accepts an INTERNALDATE at the edge of the calendar
    whose instant lies outside it: every later conversion raises OverflowError."""
    for text in (b'"01-Jan-0001 00:00:00 +2359"', b'"31-Dec-9999 23:59:59 -2359"'):
        try:
            prefix = imap_lines.fetch_prefix(b"1 (UID 1 INTERNALDATE " + text + b")")
        except Exception as exc:  # refused as mail.protocol: fine
            assert getattr(exc, "code", None) == "mail.protocol"
            continue
        if prefix.internal_date is None:  # unknown (rulings-9b R9b-3): fine
            continue
        prefix.internal_date.astimezone(UTC)
        assert prefix.internal_date > datetime(1900, 1, 1, tzinfo=UTC)


async def test_r9b_4_a_whole_mail_is_complete_whatever_size_the_server_reports(
    mail_egress: MailStubs,
) -> None:
    """R9b-4: `complete` compares the bytes read with RFC822.SIZE. Servers that only
    estimate that size (Exchange is known for it) then make every mail "truncated",
    although the server gave fewer bytes than were asked for: all it has."""
    stub = mail_egress.imap["tls"]
    whole = mail(1)
    stub.state.box.put(Mail(whole, START))
    stub.state.fetch_reply = (
        b"* 1 FETCH (UID 1 RFC822.SIZE %d BODY[]<0> {%d}\r\n" % (len(whole) + 37, len(whole))
        + whole
        + b")\r\n"
    )
    fetched = await ImapProvider().fetch_text(mail_access(mail_egress), "7-1", 100_000)
    assert fetched.raw == whole
    assert fetched.complete is True


async def test_r9b_5_a_mail_arriving_during_a_reset_is_given_once(
    mail_egress: MailStubs,
) -> None:
    """R9b-5: the reset's SEARCH has no upper UID, its cursor is the UIDNEXT that
    EXAMINE named before it. A mail arriving between the two (here: the stub names the
    UIDNEXT of the moment before it came) is given now and, as the cursor lies below
    it, again by the next call."""
    stub = mail_egress.imap["tls"]
    box = stub.state.box
    box.put(Mail(mail(1), START + timedelta(minutes=1)))
    late = box.put(Mail(mail(2), START + timedelta(minutes=2)))
    box.uidnext = late  # EXAMINE answered before the second mail came
    first = await ImapProvider().news(mail_access(mail_egress), None, START)
    # rulings-9b R9b-5: the reset leaves out UIDs at or above the UIDNEXT of its
    # EXAMINE; they come in the next call, once.
    assert [item.remote_id for item in first.items] == ["7-1"]
    box.uidnext = None
    second = await ImapProvider().news(mail_access(mail_egress), first.cursor, START)
    assert [item.remote_id for item in second.items] == [f"7-{late}"]
    third = await ImapProvider().news(mail_access(mail_egress), second.cursor, START)
    assert third.items == []
