"""Sending a draft (plan M11 decision 15, I7, task 13): from the mailbox's address alone,
to everyone named or to nobody, this version only; a refusal is `failed` and can be
edited and sent again, an outcome unknown is `unknown` (resent only by "Erneut
senden", never while a send runs, review R13-1); the copy filed where the
switch says so; the limits per ten minutes and per day; a release bound to an older
route sends nothing. Two sessions: `test_mail_sending_races.py`."""

import uuid
from datetime import timedelta
from typing import Any

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.modules.mail import sending
from app.modules.mail.draft_models import SEND_STALE, DraftState
from tests.factories_calendar import actor_of
from tests.factories_dms import People
from tests.factories_drafts import (
    BERTA,
    _mail_stubs,
    draft_clock,
    draft_row,
    draft_url,
    drafting,
    inboxed,
    mail_egress,
    mail_stubs,
    mailing,
    make_draft,
    secret_key,
    send,
    sent_messages,
)
from tests.factories_inbox import Inboxed
from tests.factories_mail import PASSWORD, USER
from tests.factories_mailboxes import audits, of, row
from tests.support.clock import SettableClock

__all__ = [
    "_mail_stubs",
    "draft_clock",
    "drafting",
    "inboxed",
    "mail_egress",
    "mail_stubs",
    "mailing",
    "secret_key",
]


def _appended(found: Inboxed) -> list[tuple[bytes, bytes, bytes]]:
    return list(found.imap.state.appended)


async def test_the_sender_is_always_the_mailboxs_address(
    people: People, drafting: Inboxed, session: AsyncSession
) -> None:
    r = await people.alice.post(
        f"/api/mailboxes/{drafting.id}/drafts",
        json={"to": [BERTA], "from": {"name": "", "address": "chef@example.test"}},
    )
    assert r.status_code == 422  # no draft names a sender
    draft = await make_draft(
        people.alice, drafting.id, cc=[{"name": "Carl", "address": "carl@bücher.de"}]
    )
    done = await send(people.alice, draft)
    assert (done["state"], done["last_code"], done["version"]) == ("sent", None, 3)
    assert done["ended_at"] is not None and done["sending_at"] is not None
    [(sender, recipients, text)] = sent_messages(drafting)
    assert sender == USER
    assert recipients == ["berta@example.test", "carl@xn--bcher-kva.de"]
    assert b"From: " + USER.encode() in text
    assert b"Bcc" not in text
    stored = await draft_row(session, draft["id"])
    assert stored is not None
    assert f"Message-ID: {stored.message_id}".encode() in text
    [entry] = await audits(session, "mail.sent")
    assert entry.details == {"mailbox_id": drafting.id, "recipients": 2}  # ids and a count
    assert entry.target_id == stored.id


async def test_send_with_a_stale_version_answers_409_and_sends_nothing(
    people: People, drafting: Inboxed
) -> None:
    draft = await make_draft(people.alice, drafting.id)
    r = await people.alice.patch(
        draft_url(draft["id"]), json={"version": draft["version"], "text": "Neu"}
    )
    assert r.json()["version"] == 2
    found = await send(people.alice, draft, expect=409)  # the version the person saw
    assert found["error"]["code"] == "mail.draft_version_conflict"
    assert found["error"]["details"] == {"current_version": 2}
    assert sent_messages(drafting) == []
    again = await send(people.alice, r.json())
    assert again["state"] == "sent"
    found = await send(people.alice, again, expect=409)
    assert found["error"]["code"] == "mail.draft_state"
    assert found["error"]["details"] == {"state": "sent"}
    assert len(sent_messages(drafting)) == 1


async def test_a_send_bound_to_an_older_route_version_is_stale_and_sends_nothing(
    people: People, drafting: Inboxed, session: AsyncSession
) -> None:
    draft = await make_draft(people.alice, drafting.id)
    bound = drafting.box["route_version"]
    r = await people.alice.patch(
        of(drafting.id), json={"version": drafting.box["version"], "password": PASSWORD}
    )
    assert r.status_code == 200, r.text
    assert r.json()["route_version"] == bound + 1  # the same password: a new route still
    actor = await actor_of(session, people.users["alice"])
    with pytest.raises(sending.Stale):
        await sending.begin(
            session, actor.org_id, uuid.UUID(draft["id"]), 1, by=None, route_version=bound
        )
    stored = await draft_row(session, draft["id"])
    assert stored is not None and stored.state == DraftState.DRAFT
    assert sent_messages(drafting) == []
    found = await sending.begin(
        session, actor.org_id, uuid.UUID(draft["id"]), 1, by=None, route_version=bound + 1
    )
    assert found.recipients == ("berta@example.test",) and "berta" not in repr(found)


async def test_a_refused_send_is_failed_and_can_be_edited_and_sent_again(
    people: People, drafting: Inboxed
) -> None:
    drafting.stubs.smtp["tls"].state.refuse.add("berta@example.test")
    two = [BERTA, {"name": "", "address": "carl@example.test"}]
    draft = await make_draft(people.alice, drafting.id, to=two)
    failed = await send(people.alice, draft)
    assert (failed["state"], failed["last_code"]) == ("failed", "mail.recipient_refused")
    assert failed["ended_at"] is None
    assert sent_messages(drafting) == []  # nobody got it, Carl neither
    r = await people.alice.patch(
        draft_url(draft["id"]),
        json={"version": failed["version"], "to": [{"name": "", "address": "carl@example.test"}]},
    )
    edited = r.json()
    assert (edited["state"], edited["last_code"]) == ("draft", None)
    done = await send(people.alice, edited)
    assert done["state"] == "sent"
    [(_, recipients, _)] = sent_messages(drafting)
    assert recipients == ["carl@example.test"]


async def test_a_failed_draft_may_be_sent_again_as_it_is(people: People, drafting: Inboxed) -> None:
    """A passing cause (here the server refusing the text) leaves it `failed`; sending
    again needs no change."""
    drafting.stubs.smtp["tls"].state.replies[b"."] = b"451 4.3.0 try later"
    draft = await make_draft(people.alice, drafting.id)
    failed = await send(people.alice, draft)
    assert (failed["state"], failed["last_code"]) == ("failed", "mail.send_refused")
    drafting.stubs.smtp["tls"].state.replies.clear()
    assert (await send(people.alice, failed))["state"] == "sent"


async def test_a_lost_answer_is_unknown_and_is_sent_again_only_by_resend(
    people: People, drafting: Inboxed, session: AsyncSession
) -> None:
    drafting.stubs.smtp["tls"].state.modes.add("drop_after_data")
    draft = await make_draft(people.alice, drafting.id)
    unknown = await send(people.alice, draft)
    assert unknown["state"] == "unknown" and unknown["last_code"] in (
        "mail.unreachable",
        "mail.protocol",
        "mail.timeout",
    )
    assert (await send(people.alice, unknown, expect=409))["error"]["code"] == "mail.draft_state"
    r = await people.alice.patch(draft_url(draft["id"]), json={"version": unknown["version"]})
    assert r.status_code == 409  # not edited while its outcome is unknown
    drafting.stubs.smtp["tls"].state.modes.clear()
    done = await send(people.alice, unknown, again=True)
    assert done["state"] == "sent"
    stored = await draft_row(session, draft["id"])
    assert stored is not None
    ids = [text for (_, _, text) in sent_messages(drafting)]
    assert len(ids) == 1 and f"Message-ID: {stored.message_id}".encode() in ids[0]


async def test_a_failed_sent_copy_leaves_the_mail_sent_with_a_code(
    people: People, drafting: Inboxed
) -> None:
    draft = await make_draft(people.alice, drafting.id)
    assert (await send(people.alice, draft))["last_code"] is None
    [(folder, flags, copy)] = _appended(drafting)
    assert b"Sent" in folder and flags == b"(\\Seen)" and b"Subject: Angebot" in copy
    drafting.imap.state.modes.add("append_no")
    draft = await make_draft(people.alice, drafting.id)
    done = await send(people.alice, draft)
    assert (done["state"], done["last_code"]) == ("sent", "mail.sent_copy_failed")
    assert len(sent_messages(drafting)) == 2


async def test_no_copy_is_filed_where_the_switch_is_off(people: People, drafting: Inboxed) -> None:
    r = await people.alice.patch(
        of(drafting.id), json={"version": drafting.box["version"], "file_sent": False}
    )
    assert r.status_code == 200, r.text
    draft = await make_draft(people.alice, drafting.id)
    assert (await send(people.alice, draft))["state"] == "sent"
    assert _appended(drafting) == []


async def _sends(people: People, drafting: Inboxed, n: int) -> list[dict[str, Any]]:
    return [await send(people.alice, await make_draft(people.alice, drafting.id)) for _ in range(n)]


async def test_sending_is_limited_per_ten_minutes_and_per_day(
    people: People,
    drafting: Inboxed,
    draft_clock: SettableClock,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    await _sends(people, drafting, sending.SEND_LIMIT)
    draft = await make_draft(people.alice, drafting.id)
    r = await people.alice.post(f"{draft_url(draft['id'])}/send", json={"version": 1})
    assert r.status_code == 429 and r.json()["error"]["code"] == "mail.send_limited"
    assert 0 < int(r.headers["retry-after"]) <= 600
    assert len(sent_messages(drafting)) == sending.SEND_LIMIT
    still = await people.alice.get(draft_url(draft["id"]))
    assert (still.json()["state"], still.json()["version"]) == ("draft", 1)  # nothing began
    monkeypatch.setattr(sending, "SEND_LIMIT", 100)
    monkeypatch.setattr(get_settings(), "mail_send_per_day", 11)  # 10 sent today
    await send(people.alice, draft)
    other = await make_draft(people.alice, drafting.id)
    r = await people.alice.post(f"{draft_url(other['id'])}/send", json={"version": 1})
    assert r.status_code == 429 and r.json()["error"]["code"] == "mail.send_limited"
    assert int(r.headers["retry-after"]) == 24 * 3600
    draft_clock.advance(timedelta(hours=24, seconds=1))
    assert (await send(people.alice, other))["state"] == "sent"


async def test_unknown_sends_count_toward_the_daily_limit(
    people: People, drafting: Inboxed, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(get_settings(), "mail_send_per_day", 1)
    drafting.stubs.smtp["tls"].state.modes.add("drop_after_data")
    unknown = await send(people.alice, await make_draft(people.alice, drafting.id))
    assert unknown["state"] == "unknown"
    drafting.stubs.smtp["tls"].state.modes.clear()
    draft = await make_draft(people.alice, drafting.id)
    r = await people.alice.post(f"{draft_url(draft['id'])}/send", json={"version": 1})
    assert r.status_code == 429 and r.json()["error"]["code"] == "mail.send_limited"


async def test_a_refused_sign_in_leaves_the_draft_failed_and_the_mailbox_to_reconnect(
    people: People, drafting: Inboxed, session: AsyncSession
) -> None:
    drafting.stubs.smtp["tls"].state.users[USER] = "ein anderes"
    failed = await send(people.alice, await make_draft(people.alice, drafting.id))
    assert (failed["state"], failed["last_code"]) == ("failed", "mail.auth_failed")
    box = await row(session, drafting.id)
    assert box is not None and box.state == "needs_reconnect"
    found = await send(people.alice, failed, expect=409)
    assert found["error"]["code"] == "mailbox.unavailable"


async def test_a_route_change_waits_while_a_send_runs(
    people: People, drafting: Inboxed, session: AsyncSession, draft_clock: SettableClock
) -> None:
    """Only a send that may still be running holds a new route back (review R13-1): a
    draft `sending` and not stale; an `unknown` one does not."""
    drafting.stubs.smtp["tls"].state.modes.add("drop_after_data")
    unknown = await send(people.alice, await make_draft(people.alice, drafting.id))
    assert unknown["state"] == "unknown"
    drafting.stubs.smtp["tls"].state.modes.clear()
    running = await make_draft(people.alice, drafting.id)
    actor = await actor_of(session, people.users["alice"])
    await sending.begin(session, actor.org_id, uuid.UUID(running["id"]), 1, by=actor)
    for stub in drafting.stubs.all():
        stub.state.users[USER] = "neu"
    r = await people.alice.patch(
        of(drafting.id), json={"version": drafting.box["version"], "password": "neu"}
    )
    assert r.status_code == 409 and r.json()["error"]["code"] == "mailbox.sending"
    r = await people.alice.post(
        f"{of(drafting.id)}/reconnect",
        json={"version": drafting.box["version"], "password": "neu"},
    )
    assert r.status_code == 409 and r.json()["error"]["code"] == "mailbox.sending"
    r = await people.alice.patch(
        of(drafting.id), json={"version": drafting.box["version"], "label": "Arbeit"}
    )
    assert r.status_code == 200, r.text  # a label is no route
    draft_clock.advance(SEND_STALE)  # no send can still run for it: it counts as unknown
    r = await people.alice.patch(
        of(drafting.id), json={"version": r.json()["version"], "password": "neu"}
    )
    assert r.status_code == 200, r.text
