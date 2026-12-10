"""The fixes of the review of M11 Task 10 beyond its proofs (`test_review_m11_task10.py`):
history read on across pages without a record against the stub (which filters after it
pages), a page token Gmail no longer takes, the forms of the news cursor, where a raw
mail lies in Gmail's answer, and the head a Gmail send reads whole."""

import base64
import io
import json
from datetime import timedelta

import pytest

from app.modules.mail import remote_ids
from app.modules.mail.gmail import mapping, raw_answer, sending
from app.modules.mail.gmail.provider import GmailProvider
from app.modules.mail.provider import Access
from tests.factories_gmail import (
    ADDRESS,
    _gmail_stub,
    gmail_access,
    gmail_egress,
    gmail_stub,
    reply,
)
from tests.mail_provider_contract import START, mail
from tests.support.clock import SettableClock
from tests.support.gmail_stub import GmailStub

__all__ = ["_gmail_stub", "gmail_access", "gmail_egress", "gmail_stub"]

PLAIN = Access(kind="gmail", username=ADDRESS, address=ADDRESS)


def provider() -> GmailProvider:
    return GmailProvider(clock=SettableClock(START + timedelta(days=30)))


async def test_history_beyond_pages_of_other_labels_is_reached_and_said_under_way(
    gmail_access: Access, gmail_egress: GmailStub
) -> None:
    state = gmail_egress.state
    first = await provider().news(gmail_access, None, START)
    for n in range(450):  # sent mail: history records without the inbox
        state.put(mail(n), arrived=START, labels=("SENT",))
    newest = state.put(mail(999), arrived=START + timedelta(minutes=1))
    cursor = first.cursor
    seen: list[str] = []
    for _ in range(3):
        found = await provider().news(gmail_access, cursor, START)
        seen += [item.remote_id for item in found.items]
        cursor = found.cursor
        if not remote_ids.news_under_way(cursor):
            break
    assert seen == [newest]
    assert not remote_ids.news_under_way(cursor)


async def test_a_history_page_gmail_no_longer_takes_reads_from_the_cursor_again(
    gmail_access: Access, gmail_egress: GmailStub
) -> None:
    state = gmail_egress.state
    first = await provider().news(gmail_access, None, START)
    added = state.put(mail(1), arrived=START + timedelta(minutes=1))
    history = remote_ids.gmail_news_cursor(first.cursor).history
    state.script("/history", 400, times=1)
    found = await provider().news(gmail_access, f"h.{history}.4000000123", START)
    assert [item.remote_id for item in found.items] == [added]
    asked = state.requests("GET", "/history")
    assert "pageToken" in dict(asked[0].query) and "pageToken" not in dict(asked[1].query)


def test_the_news_cursor_carries_a_history_page_and_reads_it_back() -> None:
    at = remote_ids.gmail_news_cursor("h.42.CAE_x-1")
    assert at == remote_ids.GmailNews(42, onward="CAE_x-1")
    assert remote_ids.gmail_news_text(at) == "h.42.CAE_x-1"
    assert remote_ids.news_under_way("h.42.CAE_x-1")
    assert not remote_ids.news_under_way("h.42")
    with pytest.raises(ValueError):
        remote_ids.gmail_news_text(remote_ids.GmailNews(42, "a", "b"))
    for bad in ("h.42.", "h.42.a.b", "h.42.a b", "h.0.a"):
        with pytest.raises(remote_ids.InvalidCursor):
            remote_ids.gmail_news_cursor(bad)


def _answer(mail_bytes: bytes, **extra: object) -> bytes:
    raw = base64.urlsafe_b64encode(mail_bytes).decode().rstrip("=")
    return json.dumps({"id": "18c0", **extra, "raw": raw}).encode()


@pytest.mark.parametrize("size", [0, 1, 2, 3, 4, 5, 100, raw_answer.SLICE // 4 * 3 + 5])
def test_the_raw_mail_is_found_in_the_answer_and_decoded_in_slices(size: int) -> None:
    mail_bytes = bytes(range(256)) * (size // 256) + bytes(range(size % 256))
    body = _answer(mail_bytes, snippet='he wrote "raw":"AAAA" here')
    span = raw_answer.span_of(body)
    assert raw_answer.decoded_length(span) == len(mail_bytes)
    assert raw_answer.decode(body, span) == mail_bytes
    spool = io.BytesIO()
    assert raw_answer.spool(body, span, spool) == len(mail_bytes)
    assert spool.getvalue() == mail_bytes
    padded = body.replace(b'"}', b'=="}') if len(mail_bytes) % 3 == 1 else body
    assert raw_answer.decode(padded, raw_answer.span_of(padded)) == mail_bytes


@pytest.mark.parametrize(
    "body",
    [
        b'{"id":"18c0"}',
        b'{"raw":"QUJD","raw":"QUJD"}',
        b'{"raw":"QU+D"}',
        b'{"raw":"Q"}',
        b'{"raw":"QUJD==="}',
        b'{"raw":"QUJD"',
        b'["raw":"QUJD"]',
        b'{"nested":{"raw":"QUJD"}}',
    ],
)
def test_an_answer_whose_raw_mail_does_not_read_is_unreadable(body: bytes) -> None:
    with pytest.raises(mapping.Unreadable):
        raw_answer.span_of(body)


@pytest.mark.parametrize(
    ("change", "why"),
    [
        ((b"Subject:", b"Bcc: carl@example.com\r\nSubject:"), "a Bcc"),
        ((b"Subject:", b"From: other@example.com\r\nSubject:"), "a second From"),
        ((b"Subject:", b"Cc: carl@example.com\r\nSubject:"), "a second Cc"),
        ((b"Subject:", b"no field here\r\nSubject:"), "a line that is no field"),
    ],
)
def test_a_head_gmail_would_send_otherwise_is_refused(
    change: tuple[bytes, bytes], why: str
) -> None:
    raw = reply()
    with pytest.raises(ValueError):
        sending.checked(
            PLAIN, raw.replace(*change, 1), ["anna@example.com", "bob@example.com"], None
        )


def test_a_folded_first_line_is_refused() -> None:
    with pytest.raises(ValueError):
        sending.head_fields(b" folded\r\nFrom: a@example.com\r\n\r\nText\r\n")
