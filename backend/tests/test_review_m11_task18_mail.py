"""Review of M11 task 18: proofs about the mail tools themselves (the fixtures of
`factories_agent_mail`). Each fails on the reviewed code."""

from app.runtime.untrusted import MAX_TOOL_CHARS
from tests.factories_agent_drive import use
from tests.factories_agent_mail import (
    MailBench,
    _mail_stubs,
    mail_bench,
    mail_egress,
    mail_stubs,
    mailing,
    secret_key,
)
from tests.factories_mailboxes import connect_imap

__all__ = ["_mail_stubs", "mail_bench", "mail_egress", "mail_stubs", "mailing", "secret_key"]

MARKER = "Schlusswort-des-ersten-Teils"


def _wide_mail(recipients: int) -> bytes:
    """An ordinary newsletter-like mail: many recipients, a text of two parts."""
    to = ",\r\n ".join(f"Person {n} <person{n}@example.test>" for n in range(recipients))
    lines = [f"Zeile {n} des Rundschreibens an alle." for n in range(170)]
    lines.append(MARKER)  # near the end of part 1 (about 6,800 characters in)
    lines += [f"Zweiter Teil, Zeile {n}." for n in range(200)]
    body = "\r\n".join(lines)
    return (
        f"From: Fremde Person <fremd@example.test>\r\nTo: {to}\r\n"
        "Subject: Rundschreiben\r\nMessage-ID: <rund-1@example.test>\r\n"
        "Date: Sun, 1 Mar 2026 09:00:00 +0000\r\nContent-Type: text/plain; charset=utf-8\r\n"
        f"\r\n{body}\r\n"
    ).encode()


async def test_r18_2_a_mail_with_many_recipients_is_still_read_whole(
    mail_bench: MailBench,
) -> None:
    """R18-2: `read_mail` puts the whole head (every To and Cc address, attachment
    names) before a part of up to 7,000 characters; beyond the loop's 8,000 the end of
    each part is cut, so the model never gets that text, in no part."""
    m = mail_bench
    remote_id = m.put(_wide_mail(60))
    ctx = await m.ctx()
    seen, whole = "", ""
    for part in (1, 2):
        result = await use(ctx, "read_mail", mailbox_id=m.id, remote_id=remote_id, part=part)
        assert not result.failed, result.text
        whole += result.text
        seen += result.text[:MAX_TOOL_CHARS]  # what the frame leaves the model
    assert MARKER in whole  # the tool read it
    assert MARKER in seen


async def test_r18_3_naming_her_mailboxes_marks_the_run_personal(mail_bench: MailBench) -> None:
    """R18-3: with two mailboxes open, `search_mail` without an id answers their ids
    and labels (by default her addresses) and leaves the run unmarked."""
    m = mail_bench
    alice = m.bench.people.alice
    second = await connect_imap(alice, m.stubs, address="zweite@example.test")
    r = await alice.patch(
        f"/api/mailboxes/{second['id']}", json={"ai_access": True, "version": second["version"]}
    )
    assert r.status_code == 200, r.text
    ctx = await m.ctx()
    named = await use(ctx, "search_mail", query="Rechnung")
    assert str(second["id"]) in named.text
    assert ctx.reads.personal
