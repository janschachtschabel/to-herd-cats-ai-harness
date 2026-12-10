"""The Gmail provider (plan M11 task 10) against the Gmail stub: the provider contract
of `tests/mail_provider_contract.py`, only the inbox, the search text as text, heads at
most eight at a time within one deadline, an expired history, sending and its
outcomes, a revoked grant and throttling."""

import io
import uuid
from datetime import UTC, datetime, timedelta

import pytest

from app.core.google_api import GoogleAccess
from app.core.google_api import NotAuthorized as GoogleNotAuthorized
from app.modules.mail import outgoing, remote_ids
from app.modules.mail.gmail import reaching
from app.modules.mail.gmail.provider import GmailProvider
from app.modules.mail.provider import (
    Access,
    MailFailed,
    NotAuthorized,
    SendRefused,
    SendUnknown,
    Throttled,
)
from tests.factories_gmail import (
    ADDRESS,
    TOKEN,
    _gmail_stub,
    gmail_access,
    gmail_egress,
    gmail_stub,
)
from tests.mail_provider_contract import CONTRACTS, START, mail
from tests.support.clock import SettableClock
from tests.support.gmail_stub import GmailStub

__all__ = ["_gmail_stub", "gmail_access", "gmail_egress", "gmail_stub"]

NOW = START + timedelta(days=30)


class GmailInbox:
    def __init__(self, stub: GmailStub) -> None:
        self.stub = stub

    def put(self, raw: bytes, *, arrived: datetime, seen: bool = False) -> str:
        return self.stub.state.put(raw, arrived=arrived, seen=seen)

    def contacts(self) -> int:
        return len(self.stub.state.log)


def provider(**values: object) -> GmailProvider:
    return GmailProvider(clock=SettableClock(NOW), **values)  # type: ignore[arg-type]


def _lists(stub: GmailStub) -> list[dict[str, list[str]]]:
    found = []
    for logged in stub.state.requests("GET", "/users/me/messages"):
        query: dict[str, list[str]] = {}
        for name, value in logged.query:
            query.setdefault(name, []).append(value)
        found.append(query)
    return found


@pytest.mark.parametrize("contract", sorted(CONTRACTS))
async def test_gmail_fulfils_the_provider_contract(
    gmail_access: Access, gmail_egress: GmailStub, contract: str
) -> None:
    await CONTRACTS[contract](provider(), gmail_access, GmailInbox(gmail_egress))


async def test_only_the_inbox_label_is_listed_and_searched(
    gmail_access: Access, gmail_egress: GmailStub
) -> None:
    state = gmail_egress.state
    shown = state.put(mail(1, body="Kiwi"), arrived=START)
    state.put(mail(2, body="Kiwi"), arrived=START, labels=("SENT",))
    state.put(mail(3, body="Kiwi"), arrived=START, labels=())  # archived
    listed = await provider().list_inbox(gmail_access, None, 10)
    found = await provider().search(gmail_access, "Kiwi", None, 10)
    assert [item.remote_id for item in listed.items] == [shown]
    assert [item.remote_id for item in found.items] == [shown]
    assert all(query["labelIds"] == ["INBOX"] for query in _lists(gmail_egress))
    since = int((NOW - timedelta(days=365)).timestamp())
    assert _lists(gmail_egress)[-1]["q"] == [f'"Kiwi" after:{since}']


async def test_search_operators_in_the_text_stay_text(
    gmail_access: Access, gmail_egress: GmailStub
) -> None:
    state = gmail_egress.state
    text = 'from:chef OR subject:"Gehalt" \\ -in:inbox'
    literal = state.put(mail(1, body=f"Wer schreibt {text}?"), arrived=START)
    state.put(mail(2, subject="Gehalt", body="von chef"), arrived=START)
    found = await provider().search(gmail_access, text, None, 10)
    assert [item.remote_id for item in found.items] == [literal]
    since = int((NOW - timedelta(days=365)).timestamp())
    sent = _lists(gmail_egress)[-1]["q"]
    assert sent == [f'"from:chef OR subject:\\"Gehalt\\" \\\\ -in:inbox" after:{since}']


async def test_a_page_asks_for_heads_at_most_eight_at_a_time_within_one_deadline(
    gmail_access: Access, gmail_egress: GmailStub
) -> None:
    state = gmail_egress.state
    for n in range(20):
        state.put(mail(n), arrived=START + timedelta(minutes=n))
    state.head_delay = 0.3
    page = await provider().list_inbox(gmail_access, None, 20)
    assert len(page.items) == 20 and page.next is None
    assert state.most_in_flight == 8
    # Each head alone takes less than the deadline; three rounds of eight do not:
    # the deadline holds for the whole page, never per request.
    with pytest.raises(MailFailed) as caught:
        await provider(call_seconds=0.7).list_inbox(gmail_access, None, 20)
    assert caught.value.code == "mail.timeout"


async def test_an_expired_history_rereads_from_the_floor_without_duplicates(
    gmail_access: Access, gmail_egress: GmailStub
) -> None:
    state = gmail_egress.state
    state.put(mail(100), arrived=START - timedelta(days=2))
    state.put(mail(101), arrived=START - timedelta(hours=1))  # after the q's day, before
    first_id = state.put(mail(1), arrived=START + timedelta(minutes=1))
    first = await provider().news(gmail_access, None, START)
    assert [item.remote_id for item in first.items] == [first_id] and not first.reset
    later = [state.put(mail(n), arrived=START + timedelta(hours=n)) for n in range(2, 62)]
    state.expire_history()
    second = await provider().news(gmail_access, first.cursor, START)
    assert second.reset and len(second.items) == 50
    assert remote_ids.news_under_way(second.cursor)
    third = await provider().news(gmail_access, second.cursor, START)
    assert not third.reset and not remote_ids.news_under_way(third.cursor)
    seen = [item.remote_id for item in second.items + third.items]
    assert len(seen) == len(set(seen)) == 61
    assert set(seen) == {first_id, *later}
    assert [i.remote_id for i in second.items] == sorted(
        (i.remote_id for i in second.items), key=lambda rid: state.messages[rid].internal
    )  # oldest first within a call
    assert (await provider().news(gmail_access, third.cursor, START)).items == []
    newest = state.put(mail(99), arrived=START + timedelta(days=5))
    fourth = await provider().news(gmail_access, third.cursor, START)
    assert [item.remote_id for item in fourth.items] == [newest]


async def test_more_than_a_page_of_history_goes_on_where_it_stopped(
    gmail_access: Access, gmail_egress: GmailStub
) -> None:
    state = gmail_egress.state
    first = await provider().news(gmail_access, None, START)
    added = [state.put(mail(n), arrived=START + timedelta(minutes=n)) for n in range(120)]
    seen: list[str] = []
    cursor = first.cursor
    for _ in range(4):
        found = await provider().news(gmail_access, cursor, START)
        assert len(found.items) <= 50 and not found.reset
        seen += [item.remote_id for item in found.items]
        cursor = found.cursor
    assert seen == added


def _reply(to: str = "Anna <anna@example.com>", **extra: str) -> bytes:
    fields = {"From": ADDRESS, "To": to, "Cc": "bob@example.com", "Subject": "Re: Frage"}
    fields.update(extra)
    head = "".join(f"{name}: {value}\r\n" for name, value in fields.items())
    return f"{head}\r\nHallo zurueck\n".encode()


async def test_a_reply_is_sent_into_its_thread(
    gmail_access: Access, gmail_egress: GmailStub
) -> None:
    thread = "18c00000000000aa"
    recipients = ["bob@example.com", "anna@example.com"]
    await provider().send(gmail_access, _reply(), recipients, thread=thread)
    assert gmail_egress.state.sent == [{"raw": outgoing.crlf(_reply()), "threadId": thread}]
    sent_requests = gmail_egress.state.requests("POST", "/messages/send")
    assert len(sent_requests) == 1 and sent_requests[0].token == TOKEN
    asked = len(gmail_egress.state.log)
    assert await provider().file_sent(gmail_access, _reply()) is True
    for raw, rcpts, thread_id in (
        (_reply(Bcc="carl@example.com"), recipients, None),  # Gmail would send to it
        (_reply(), ["anna@example.com"], None),  # Bob is in the head
        (_reply(), [*recipients, "carl@example.com"], None),
        (_reply(From="other@example.com"), recipients, None),
        (_reply(), recipients, "1-2\r\nX"),
    ):
        with pytest.raises(ValueError):
            await provider().send(gmail_access, raw, rcpts, thread=thread_id)
    assert len(gmail_egress.state.log) == asked  # nothing asked for any of them


async def test_a_large_message_is_not_fetched_whole(
    gmail_access: Access, gmail_egress: GmailStub
) -> None:
    state = gmail_egress.state
    whole = mail(1, body="z" * 300_000)
    remote = state.put(whole, arrived=START)
    fetched = await provider().fetch_text(gmail_access, remote, 2048)
    assert (fetched.complete, fetched.size) == (False, len(whole))
    assert fetched.raw.startswith(b"From: Sender 1") and fetched.raw.endswith(b"\r\n\r\n")
    formats = [dict(r.query).get("format") for r in state.requests("GET", f"/{remote}")]
    assert "raw" not in formats
    with pytest.raises(MailFailed) as caught:
        await provider().fetch_to(gmail_access, remote, io.BytesIO(), 100_000)
    assert caught.value.code == "mail.too_large"
    assert "raw" not in [dict(r.query).get("format") for r in state.requests("GET", f"/{remote}")]
    # An estimate Gmail gets wrong: the raw answer beyond its cap is never read whole.
    state.size_estimates[remote] = 100
    low = await provider().fetch_text(gmail_access, remote, 2048)
    assert not low.complete and len(low.raw) <= 2048
    with pytest.raises(MailFailed) as caught:
        await provider().fetch_to(gmail_access, remote, io.BytesIO(), 100_000)
    assert caught.value.code == "mail.too_large"


@pytest.mark.parametrize(
    ("status", "reason", "kind", "code"),
    [
        (500, None, SendUnknown, "mail.unreachable"),
        (503, None, SendUnknown, "mail.unreachable"),
        (408, None, SendUnknown, "mail.timeout"),
        (429, None, SendUnknown, "mail.throttled"),
        (400, "invalidArgument", SendRefused, "mail.send_refused"),
        (403, "insufficientPermissions", SendRefused, "mail.auth_failed"),
        (403, "rateLimitExceeded", SendRefused, "mail.throttled"),
        (401, None, SendRefused, "mail.auth_failed"),
    ],
)
async def test_a_5xx_on_send_is_unknown_and_a_400_is_refused(
    gmail_access: Access,
    gmail_egress: GmailStub,
    status: int,
    reason: str | None,
    kind: type[MailFailed],
    code: str,
) -> None:
    gmail_egress.state.script("/messages/send", status, reason=reason, times=2)
    with pytest.raises(kind) as caught:
        await provider().send(
            gmail_access, _reply(), ["anna@example.com", "bob@example.com"], thread=None
        )
    assert caught.value.code == code and gmail_egress.state.sent == []
    assert caught.value.__cause__ is None and caught.value.__context__ is None


async def test_a_send_cut_by_its_deadline_is_unknown(
    gmail_access: Access, gmail_egress: GmailStub
) -> None:
    gmail_egress.state.head_delay = 0.0
    with pytest.raises(SendUnknown) as caught:
        await provider(call_seconds=0.0001).send(
            gmail_access, _reply(), ["anna@example.com", "bob@example.com"], thread=None
        )
    assert caught.value.code == "mail.timeout"


async def test_a_revoked_grant_is_not_authorized(
    gmail_access: Access, gmail_egress: GmailStub
) -> None:
    gmail_egress.state.refused.add(TOKEN)
    for asked in (
        provider().check(gmail_access),
        provider().list_inbox(gmail_access, None, 5),
        provider().news(gmail_access, None, START),
    ):
        with pytest.raises(NotAuthorized):
            await asked
    with pytest.raises(SendRefused) as caught:
        await provider().send(
            gmail_access, _reply(), ["anna@example.com", "bob@example.com"], thread=None
        )
    assert caught.value.code == "mail.auth_failed"
    # Google refusing the renewal itself (the grant revoked): the same.
    renewals: list[str] = []

    async def headers() -> dict[str, str]:
        return {"Authorization": f"Bearer {TOKEN}"}

    async def renew() -> None:
        renewals.append("asked")
        raise GoogleNotAuthorized()

    revoked = Access(
        kind="gmail",
        username=ADDRESS,
        address=ADDRESS,
        google=GoogleAccess(uuid.uuid4(), "mail", headers, renew, reaching.ORIGINS),
    )
    with pytest.raises(NotAuthorized):
        await provider().check(revoked)
    assert renewals == ["asked"]


async def test_throttling_carries_the_wait(gmail_access: Access, gmail_egress: GmailStub) -> None:
    state = gmail_egress.state
    state.script("/users/me/messages", 429, retry_after="17")
    with pytest.raises(Throttled) as caught:
        await provider().list_inbox(gmail_access, None, 5)
    assert caught.value.retry_after == 17
    state.script("/labels/INBOX", 403, reason="userRateLimitExceeded")
    with pytest.raises(Throttled) as caught:
        await provider().check(gmail_access)
    assert caught.value.retry_after == 60
    state.script("/labels/INBOX", 403, reason="accessNotConfigured")
    with pytest.raises(MailFailed) as refused:
        await provider().check(gmail_access)
    assert refused.value.code == "mail.account_refused"
    state.script("/labels/INBOX", 502)
    with pytest.raises(MailFailed) as down:
        await provider().check(gmail_access)
    assert down.value.code == "mail.unreachable"


async def test_ids_and_cursors_are_checked_before_gmail_is_asked(
    gmail_access: Access, gmail_egress: GmailStub
) -> None:
    for bad in ("p.", "p.a b", "h.0", "r.5", "r.5.", "q.1", "1-2"):
        with pytest.raises(remote_ids.InvalidCursor):
            await provider().list_inbox(gmail_access, bad, 5)
        with pytest.raises(remote_ids.InvalidCursor):
            await provider().news(gmail_access, bad, START)
    for limit in (0, 51):
        with pytest.raises(ValueError):
            await provider().list_inbox(gmail_access, None, limit)
    with pytest.raises(ValueError):
        await provider().fetch_text(gmail_access, "18c0", 0)
    assert gmail_egress.state.log == []


async def test_a_stale_page_and_a_vanished_mail(
    gmail_access: Access, gmail_egress: GmailStub
) -> None:
    state = gmail_egress.state
    ids = [state.put(mail(n), arrived=START + timedelta(minutes=n)) for n in range(3)]
    with pytest.raises(MailFailed) as caught:
        await provider().list_inbox(gmail_access, "p.4999999999", 5)
    assert caught.value.code == "mail.cursor_stale"
    state.gone.add(ids[1])  # gone between the listing and its head
    page = await provider().list_inbox(gmail_access, None, 5)
    assert [item.remote_id for item in page.items] == [ids[2], ids[0]]
    with pytest.raises(MailFailed) as gone:
        await provider().fetch_text(gmail_access, ids[1], 100)
    assert gone.value.code == "mail.not_found"
    assert page.items[0].date == datetime(2026, 3, 1, 9, 2, tzinfo=UTC)
