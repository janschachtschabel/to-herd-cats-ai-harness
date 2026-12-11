"""Proofs of the review of M11 Task 10 (Gmail provider; `.superpowers/sdd/m11/
review-task-10.md`), each red on the reviewed head `a108eb1`."""

import asyncio
import base64
import io
import json
from collections.abc import Collection, Mapping, Sequence
from datetime import UTC, datetime, timedelta

import pytest

from app.core.google_api import Answer
from app.modules.mail import remote_ids
from app.modules.mail.gmail import news as gmail_news
from app.modules.mail.gmail import reading, sending
from app.modules.mail.gmail.provider import GmailProvider
from app.modules.mail.mime.headers import Address
from app.modules.mail.mime.writing import Outgoing, compose
from app.modules.mail.outgoing import MAX_RECIPIENTS
from app.modules.mail.provider import Access, SendUnknown
from tests.factories_gmail import (
    ADDRESS,
    _gmail_stub,
    gmail_access,
    gmail_egress,
    gmail_stub,
    reply,
)
from tests.mail_provider_contract import START
from tests.support.clock import SettableClock
from tests.support.gmail_stub import GmailStub

__all__ = ["_gmail_stub", "gmail_access", "gmail_egress", "gmail_stub"]

PLAIN = Access(kind="gmail", username=ADDRESS, address=ADDRESS)


def provider() -> GmailProvider:
    return GmailProvider(clock=SettableClock(START + timedelta(days=30)))


def test_r10_1_a_mail_to_fifty_people_with_long_names_is_one_gmail_sends() -> None:
    """Decision 15 allows 50 recipients; `writing.compose` writes their names. The head
    check reads To through `fields_of`, which cuts a field at 10,000 characters, so the
    mail SMTP sends is a `ValueError` for a Gmail mailbox."""
    people = tuple(
        Address("Dr. " + "Maximiliane " * 16, f"person{n:02d}@department.example.com")
        for n in range(MAX_RECIPIENTS)
    )
    raw = compose(
        Outgoing(people, (), "Einladung", "Hallo zusammen", None, ()),
        sender=Address("Team", ADDRESS),
        message_id="<review-10@example.com>",
        now=datetime(2026, 12, 10, tzinfo=UTC),
    )
    message, _ = sending.checked(PLAIN, raw, [one.address for one in people], None)
    assert message.startswith(b"From:")


def test_r10_4_a_second_to_field_is_seen_before_gmail_is_asked() -> None:
    """Gmail sends to the addresses of the head. The check reads the first To and the
    first Cc only: a further field of the name is not compared with the recipients."""
    raw = reply().replace(b"Subject:", b"To: carl@example.com\r\nSubject:", 1)
    with pytest.raises(ValueError):
        sending.checked(PLAIN, raw, ["anna@example.com", "bob@example.com"], None)


class _RawMail:
    """An `Asking` that answers `messages.get` with one mail."""

    def __init__(self, mail: bytes) -> None:
        self.minimal = json.dumps({"id": "18c0", "sizeEstimate": len(mail)}).encode()
        raw = base64.urlsafe_b64encode(mail).decode().rstrip("=")
        self.raw = json.dumps({"id": "18c0", "sizeEstimate": len(mail), "raw": raw}).encode()

    async def get(
        self,
        path: str,
        params: Mapping[str, str | Sequence[str]],
        max_bytes: int,
        *,
        allow: Collection[int] = (),
    ) -> Answer:
        return Answer(200, self.minimal if params.get("format") == "minimal" else self.raw, None)


class _Spool(io.BytesIO):
    def __init__(self) -> None:
        super().__init__()
        self.on_loop = False

    def write(self, data: object) -> int:
        try:
            asyncio.get_running_loop()
        except RuntimeError:
            pass
        else:
            self.on_loop = True
        return super().write(data)  # type: ignore[arg-type]


async def test_r10_2_a_fetched_mail_is_decoded_and_spooled_off_the_event_loop() -> None:
    """`fetch_to` parses Gmail's JSON answer (up to 4/3 of `HERD_MAIL_MAX_BYTES`),
    decodes it and writes the file on the event loop: 0.3 s without any other request
    served for a mail of 25 MiB, measured. IMAP spools in the pool's thread."""
    spool = _Spool()
    mail = b"Subject: x\r\n\r\n" + b"y" * 100_000
    written = await reading.fetch_to(_RawMail(mail), "18c0", spool, len(mail))  # type: ignore[arg-type]
    assert written == len(mail) and spool.getvalue() == mail
    assert not spool.on_loop


class _QuietHistory:
    """An `Asking` whose history has nothing for the inbox on its first pages (Gmail
    filters `labelId` and `historyTypes` after it pages: a page may hold no record and
    still name a next one), then one mail."""

    def __init__(self, quiet_pages: int) -> None:
        self.quiet_pages = quiet_pages
        self.asked: list[dict[str, str]] = []

    async def get(
        self,
        path: str,
        params: Mapping[str, str | Sequence[str]],
        max_bytes: int,
        *,
        allow: Collection[int] = (),
    ) -> Answer:
        if path != "history":
            return Answer(404, b"{}", None)  # the mail's head: gone, left out
        self.asked.append({name: str(value) for name, value in params.items()})
        page = int(str(params.get("pageToken", "0")))
        if page < self.quiet_pages:
            body: dict[str, object] = {"historyId": "9000", "nextPageToken": str(page + 1)}
        else:
            added = {"message": {"id": "18c0000000000001", "labelIds": ["INBOX"]}}
            body = {"historyId": "9000", "history": [{"id": "8999", "messagesAdded": [added]}]}
        return Answer(200, json.dumps(body).encode(), None)

    async def each(self, keys: Sequence[str], one: object) -> list[object]:
        return []  # the heads: none here, the cursor is what is judged


async def test_r10_3_history_pages_without_a_record_do_not_hold_the_news_for_good() -> None:
    """After `HISTORY_PAGES` pages without a record the cursor is the one the call
    began with and no page is remembered: every later call reads the same pages again
    and never reaches what lies behind them."""
    history = _QuietHistory(quiet_pages=gmail_news.HISTORY_PAGES + 2)
    cursor = "h.100"
    floor = datetime(2026, 1, 1, tzinfo=UTC)
    for _ in range(5):
        before = len(history.asked)
        found = await gmail_news.news(history, cursor, floor)  # type: ignore[arg-type]
        assert history.asked[before:] != history.asked[:before] or before == 0, (
            "the call asked exactly what the call before it asked"
        )
        cursor = found.cursor
        if remote_ids.gmail_news_cursor(cursor).history >= 8999:
            return
    pytest.fail("the history behind the quiet pages was never reached")


async def test_r10_5_an_answer_to_a_send_that_is_no_refusal_is_unknown(
    gmail_access: Access, gmail_egress: GmailStub
) -> None:
    """Plan Task 10: a 4xx but 408/429 is `SendRefused`, anything else `SendUnknown`
    (as R9c-2 for SMTP). A 3xx counts as refused."""
    gmail_egress.state.script("/messages/send", 302)
    with pytest.raises(SendUnknown):
        await provider().send(
            gmail_access, reply(), ["anna@example.com", "bob@example.com"], thread=None
        )


async def test_r10_6_a_mail_with_a_huge_head_still_opens(
    gmail_access: Access, gmail_egress: GmailStub
) -> None:
    """A list shows a mail whose head is beyond its cap with an empty head
    (`reading._bare`); opening the same mail is `mail.too_large`, whatever the budget:
    `fetch_text` asks the whole head under `FULL_HEAD_BYTES` and has no way on."""
    filler = "".join(f"X-Filler-{n}: {'f' * 900}\r\n" for n in range(1300))
    whole = f"From: a@example.com\r\nSubject: Gross\r\n{filler}\r\nText\r\n".encode()
    assert len(whole) > reading.FULL_HEAD_BYTES
    remote = gmail_egress.state.put(whole, arrived=START)
    listed = await provider().list_inbox(gmail_access, None, 10)
    assert [item.remote_id for item in listed.items] == [remote]
    fetched = await provider().fetch_text(gmail_access, remote, 4 * 1024 * 1024)
    assert fetched.raw == whole and fetched.complete
