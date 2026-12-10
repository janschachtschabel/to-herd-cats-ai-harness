"""Review of M11 Task 14 (a mail taken over into a ticket or a thread): proofs of the
findings in `.superpowers/sdd/m11/review-task-14.md`. Each test fails at `fa790fa`."""

from tests.factories_dms import People
from tests.factories_inbox import mime
from tests.factories_takeover import (
    Taking,
    _mail_stubs,
    as_ticket,
    into_thread,
    mail_egress,
    mail_stubs,
    mailing,
    secret_key,
    taking,
)

__all__ = ["_mail_stubs", "mail_egress", "mail_stubs", "mailing", "secret_key", "taking"]

# The last second of the year 9999 west of Greenwich: a date `email.utils` reads and
# `datetime.astimezone(UTC)` cannot hold (it lies in the year 10000).
LATE = b"Date: Fri, 31 Dec 9999 23:59:59 -1200\r\n"


def _late(subject: str) -> bytes:
    return mime(subject, "Hallo").replace(b"Date: Sun, 1 Mar 2026 09:00:00 +0000\r\n", LATE)


async def test_r14_1_a_mail_dated_beyond_utcs_last_day_is_shown_and_cannot_be_taken_over(
    people: People, taking: Taking
) -> None:
    """R14-1: `quoting._head` converts the mail's date to UTC unguarded; a stranger's
    `Date` header ends the take-over in an unhandled `OverflowError`."""
    remote = taking.box.put(_late("Spaet"))
    r = await people.bob.get(f"/api/mailboxes/{taking.box.id}/messages/{remote}")
    assert r.status_code == 200, r.text  # the inbox shows the mail
    r = await as_ticket(people.bob, taking.box, remote, taking.space.id)
    assert r.status_code == 201, r.text
    r = await into_thread(people.bob, taking.box, remote, taking.channel_id)
    assert r.status_code == 201, r.text


async def test_r14_1_a_reply_to_such_a_mail_is_drafted(people: People, taking: Taking) -> None:
    """R14-1, the same conversion in `draft_texts.reply_of` (Task 13's quote line)."""
    remote = taking.box.put(_late("Spaet"))
    url = f"/api/mailboxes/{taking.box.id}/messages/{remote}/reply"
    r = await people.bob.post(url, json={})
    assert r.status_code == 201, r.text
