"""The private path of Gmail (plan M11 task 10, I9, I10): what a mail holds and the
access token never reach a log line, an error's words or an access's repr, whatever
the provider does with them (lists, search, reading, news, sending) and however it
fails; the search text goes to Gmail only inside `q`."""

import io
import logging
from datetime import timedelta

import pytest

from app.modules.mail.gmail.provider import GmailProvider
from app.modules.mail.provider import Access, MailFailed
from tests.factories_gmail import TOKEN, _gmail_stub, gmail_access, gmail_egress, gmail_stub
from tests.mail_provider_contract import START, mail
from tests.support.clock import SettableClock
from tests.support.gmail_stub import ADDRESS, GmailStub

__all__ = ["_gmail_stub", "gmail_access", "gmail_egress", "gmail_stub"]

SECRET_SUBJECT = "Kuendigung-Vertraulich-4711"
SECRET_BODY = "Gehalt-Geheim-0815"


async def test_nothing_of_a_mail_or_the_token_reaches_logs_or_errors(
    gmail_access: Access, gmail_egress: GmailStub, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.DEBUG)
    provider = GmailProvider(clock=SettableClock(START + timedelta(days=1)))
    state = gmail_egress.state
    remote = state.put(mail(1, subject=SECRET_SUBJECT, body=SECRET_BODY), arrived=START)
    failures: list[BaseException] = []
    page = await provider.list_inbox(gmail_access, None, 5)
    assert page.items[0].head.subject == SECRET_SUBJECT  # the caller gets it, nothing else
    await provider.search(gmail_access, SECRET_BODY, None, 5)
    await provider.fetch_text(gmail_access, remote, 100_000)
    await provider.fetch_to(gmail_access, remote, io.BytesIO(), 100_000)
    await provider.news(gmail_access, None, START)
    raw = (
        f"From: {ADDRESS}\r\nTo: anna@example.com\r\nSubject: {SECRET_SUBJECT}\r\n\r\n"
        f"{SECRET_BODY}\r\n"
    ).encode()
    await provider.send(gmail_access, raw, ["anna@example.com"], thread=None)
    for status in (400, 401, 403, 429, 500):
        state.script("", status, reason="invalidArgument", times=10)
        for asked in (
            provider.fetch_text(gmail_access, remote, 100_000),
            provider.send(gmail_access, raw, ["anna@example.com"], thread=None),
        ):
            with pytest.raises(MailFailed) as caught:
                await asked
            failures.append(caught.value)
        state.scripted.clear()
    ours = [r for r in caplog.records if not r.name.startswith("uvicorn")]  # the stub's own
    shown = "".join(f"{r.getMessage()}{r.exc_text or ''}" for r in ours)
    shown += "".join(f"{f!s}{f!r}{f.args!r}" for f in failures)
    shown += repr(gmail_access)
    for secret in (SECRET_SUBJECT, SECRET_BODY, TOKEN):
        assert secret not in shown
    for failure in failures:
        assert failure.__context__ is None or failure.__suppress_context__
    searched = [r for r in state.log if r.path.endswith("/messages") and SECRET_BODY in str(r)]
    assert all(dict(r.query)["q"].startswith(f'"{SECRET_BODY}"') for r in searched)
    assert searched
