"""What every `MailProvider` does when reading (plan M11 Task 9b; Task 10 runs the same
for Gmail, `test_mail_gmail.py`): each contract is a coroutine over a provider, an access and an inbox the
test fills (`ContractInbox`), parametrized in each provider's test file
(`test_mail_imap.py::test_imap_fulfils_the_provider_contract`)."""

import io
from collections.abc import Awaitable, Callable
from datetime import UTC, datetime, timedelta
from typing import Protocol

import pytest

from app.modules.mail.mime.headers import read_head
from app.modules.mail.provider import Access, MailFailed, MailProvider
from app.modules.mail.remote_ids import InvalidCursor, InvalidRemoteId, InvalidSearch

START = datetime(2026, 3, 1, 9, 0, tzinfo=UTC)


class ContractInbox(Protocol):
    def put(self, raw: bytes, *, arrived: datetime, seen: bool = False) -> str:
        """A mail in the inbox; its remote id."""
        ...

    def contacts(self) -> int:
        """How often the server was reached (connections or requests)."""
        ...


def mail(number: int, *, subject: str | None = None, body: str = "") -> bytes:
    return (
        f"From: Sender {number} <s{number}@example.test>\r\n"
        f"Subject: {subject or f'Mail {number}'}\r\n"
        f"Message-ID: <c{number}@example.test>\r\nDate: Sun, 1 Mar 2026 09:00:00 +0000\r\n"
        f"Content-Type: text/plain; charset=utf-8\r\n\r\n{body or f'Body {number}'}\r\n"
    ).encode()


type Contract = Callable[[MailProvider, Access, ContractInbox], Awaitable[None]]


async def lists_newest_first_in_pages(
    provider: MailProvider, access: Access, inbox: ContractInbox
) -> None:
    ids = [inbox.put(mail(n), arrived=START + timedelta(minutes=n), seen=n == 2) for n in range(7)]
    seen: list[str] = []
    cursor = None
    for _ in range(5):
        page = await provider.list_inbox(access, cursor, 3)
        assert len(page.items) <= 3
        seen += [item.remote_id for item in page.items]
        cursor = page.next
        if cursor is None:
            break
    assert seen == list(reversed(ids))
    first = (await provider.list_inbox(access, None, 1)).items[0]
    assert first.head.subject == "Mail 6" and first.head.sender.address == "s6@example.test"
    assert first.date == START + timedelta(minutes=6) and first.size == len(mail(6))
    assert [item.seen for item in (await provider.list_inbox(access, None, 7)).items][4] is True


async def searches_its_text(provider: MailProvider, access: Access, inbox: ContractInbox) -> None:
    for n in range(4):
        inbox.put(mail(n, body="Kiwi" if n % 2 else "Apfel"), arrived=START + timedelta(minutes=n))
    found = await provider.search(access, "kiwi", None, 1)
    assert [item.head.subject for item in found.items] == ["Mail 3"]
    rest = await provider.search(access, "kiwi", found.next, 5)
    assert [item.head.subject for item in rest.items] == ["Mail 1"] and rest.next is None
    assert (await provider.search(access, "Banane", None, 5)).items == []


async def fetches_text_within_its_budget(
    provider: MailProvider, access: Access, inbox: ContractInbox
) -> None:
    whole = mail(1, body="x" * 5000)
    remote = inbox.put(whole, arrived=START)
    small = await provider.fetch_text(access, remote, 1000)
    # At most the budget, from the mail's start: IMAP its first 1,000 bytes, Gmail its
    # head alone (Task 10: the raw mail only when it fits the budget).
    assert 0 < len(small.raw) <= 1000 and small.raw == whole[: len(small.raw)]
    assert not small.complete and small.size == len(whole)
    assert read_head(small.raw).subject == "Mail 1"
    full = await provider.fetch_text(access, remote, 100_000)
    assert full.raw == whole and full.complete


async def spools_a_whole_mail(provider: MailProvider, access: Access, inbox: ContractInbox) -> None:
    whole = mail(1, body="y" * 20_000)
    remote = inbox.put(whole, arrived=START)
    file = io.BytesIO()
    assert await provider.fetch_to(access, remote, file, 100_000) == len(whole)
    assert file.getvalue() == whole
    with pytest.raises(MailFailed) as caught:
        await provider.fetch_to(access, remote, io.BytesIO(), 1000)
    assert caught.value.code == "mail.too_large"


async def tells_what_is_new(provider: MailProvider, access: Access, inbox: ContractInbox) -> None:
    inbox.put(mail(1), arrived=START - timedelta(hours=1))
    first = await provider.news(access, None, START)
    assert first.items == [] and not first.reset
    later = [inbox.put(mail(n), arrived=START + timedelta(minutes=n)) for n in (2, 3)]
    second = await provider.news(access, first.cursor, START)
    assert [item.remote_id for item in second.items] == later and not second.reset
    third = await provider.news(access, second.cursor, START)
    assert third.items == []


async def refuses_malformed_ids_before_any_contact(
    provider: MailProvider, access: Access, inbox: ContractInbox
) -> None:
    before = inbox.contacts()
    for bad in ("1-2\r\nA1 STORE 1 +FLAGS (\\Deleted)", "x", "", "1-2 3"):
        with pytest.raises(InvalidRemoteId):
            await provider.fetch_text(access, bad, 100)
        with pytest.raises(InvalidRemoteId):
            await provider.fetch_to(access, bad, io.BytesIO(), 100)
        with pytest.raises(InvalidCursor):
            await provider.list_inbox(access, bad, 5)
        with pytest.raises(InvalidCursor):
            await provider.news(access, bad, START)
    for text in ("", " ", "a\r\nb", "x" * 201, "a\x00"):
        with pytest.raises(InvalidSearch):
            await provider.search(access, text, None, 5)
    assert inbox.contacts() == before


CONTRACTS: dict[str, Contract] = {
    "lists_newest_first_in_pages": lists_newest_first_in_pages,
    "searches_its_text": searches_its_text,
    "fetches_text_within_its_budget": fetches_text_within_its_budget,
    "spools_a_whole_mail": spools_a_whole_mail,
    "tells_what_is_new": tells_what_is_new,
    "refuses_malformed_ids_before_any_contact": refuses_malformed_ids_before_any_contact,
}
