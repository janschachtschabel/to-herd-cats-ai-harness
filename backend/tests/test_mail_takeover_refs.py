"""A mail's bond after it was taken over (plan M11 decision 16, task 14): a ticket's
refs, paged; a reply from the ticket names its ref; the loser of a race at the unique
index keeps no ticket; whether a ticket or a message came from a mail."""

import uuid

import pytest
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.mail import takeover
from app.modules.mail.draft_models import MailDraft
from app.modules.mail.ref_models import MailRef, identity_hash
from app.modules.mail.ref_repository import RefRepository
from app.modules.tickets.models import WorkItem
from tests.factories_dms import People
from tests.factories_drafts import reply_url
from tests.factories_inbox import mime
from tests.factories_takeover import (
    Taking,
    _mail_stubs,
    as_ticket,
    into_thread,
    mail_egress,
    mail_stubs,
    mailing,
    refs_url,
    secret_key,
    take_ticket,
    taking,
)

__all__ = ["_mail_stubs", "mail_egress", "mail_stubs", "mailing", "secret_key", "taking"]


async def _ref(session: AsyncSession, ref_id: object) -> MailRef:
    found = await session.scalar(
        select(MailRef)
        .where(MailRef.id == uuid.UUID(str(ref_id)))
        .execution_options(populate_existing=True)
    )
    assert found is not None
    return found


async def test_the_refs_of_a_ticket_are_paginated(
    people: People, taking: Taking, session: AsyncSession
) -> None:
    remote = taking.box.put(mime("Angebot", "Hallo"))
    taken = await take_ticket(people.bob, taking.box, remote, taking.space.id)
    first = await _ref(session, taken["ref"]["id"])
    refs = RefRepository(session, first.org_id)
    for n in range(2):  # two more mails' refs on the same ticket, written below the API
        await refs.add(
            MailRef(
                org_id=first.org_id,
                mailbox_id=first.mailbox_id,
                remote_id=first.remote_id,
                message_id=f"<more{n}@example.test>",
                message_id_hash=identity_hash(f"<more{n}@example.test>", first.remote_id),
                ticket_id=first.ticket_id,
                space_id=first.space_id,
            )
        )
    seen: list[str] = []
    cursor = None
    while True:
        params: dict[str, object] = {"limit": 2, **({"cursor": cursor} if cursor else {})}
        r = await people.bob.get(refs_url(taken["ticket_number"]), params=params)
        assert r.status_code == 200, r.text
        assert r.headers["cache-control"] == "no-store"
        seen += [item["id"] for item in r.json()["items"]]
        cursor = r.json()["next_cursor"]
        if cursor is None:
            break
    assert seen[0] == str(first.id) and len(seen) == 3 == len(set(seen))
    r = await people.bob.get(refs_url(taken["ticket_number"]), params={"limit": 101})
    assert r.status_code == 422, r.text


async def test_a_reply_from_the_ticket_keeps_its_ref(
    people: People, taking: Taking, session: AsyncSession
) -> None:
    remote = taking.box.put(mime("Angebot", "Hallo"))
    taken = await take_ticket(people.bob, taking.box, remote, taking.space.id)
    ref_id = taken["ref"]["id"]
    url = reply_url(taking.box.id, remote)
    r = await people.bob.post(url, json={"mail_ref_id": ref_id})
    assert r.status_code == 201, r.text
    assert r.json()["mail_ref_id"] == ref_id
    stored = await session.scalar(
        select(MailDraft.mail_ref_id).where(MailDraft.id == uuid.UUID(r.json()["id"]))
    )
    assert str(stored) == ref_id
    other = taking.box.put(mime("Anderes", "x").replace(b"<m1@", b"<m9@"))
    for target, ref in ((url, str(uuid.uuid4())), (reply_url(taking.box.id, other), ref_id)):
        r = await people.bob.post(target, json={"mail_ref_id": ref})
        assert r.status_code == 404, r.text
        assert r.json()["error"]["code"] == "mail.ref_not_found"
    row = await _ref(session, ref_id)
    row.message_id = "<renumbered@example.test>"  # the mailbox gave the uid another mail
    await session.flush()
    r = await people.bob.post(url, json={"mail_ref_id": ref_id})
    assert r.status_code == 409, r.text
    assert r.json()["error"]["code"] == "mail.ref_moved"


async def test_the_loser_of_a_race_keeps_no_ticket_and_hears_the_winners_key(
    people: People, taking: Taking, session: AsyncSession, monkeypatch: pytest.MonkeyPatch
) -> None:
    remote = taking.box.put(mime("Angebot", "Hallo"))
    taken = await take_ticket(people.bob, taking.box, remote, taking.space.id)
    again = taking.box.put(mime("Angebot", "Hallo"))
    looked = takeover.TakeoverService._not_taken
    calls = 0

    async def late(self: takeover.TakeoverService, *args: object) -> None:
        nonlocal calls
        calls += 1
        if calls > 1:  # the first look missed the winner: it committed just after
            await looked(self, *args)  # type: ignore[arg-type]

    monkeypatch.setattr(takeover.TakeoverService, "_not_taken", late)
    r = await as_ticket(people.alice, taking.box, again, taking.space.id)
    assert r.status_code == 409, r.text
    error = r.json()["error"]
    assert error["code"] == "mail.already_taken"
    assert error["details"] == {"key": taken["ticket_key"], "number": taken["ticket_number"]}
    assert await session.scalar(select(func.count()).select_from(WorkItem)) == 1


async def test_a_ticket_or_a_message_says_whether_it_came_from_a_mail(
    people: People, taking: Taking, session: AsyncSession
) -> None:
    remote = taking.box.put(mime("Angebot", "Hallo"))
    taken = await take_ticket(people.bob, taking.box, remote, taking.space.id)
    ref = await _ref(session, taken["ref"]["id"])
    assert ref.ticket_id is not None
    assert await takeover.from_outside_ticket(session, ref.ticket_id)
    assert not await takeover.from_outside_ticket(session, uuid.uuid4())
    r = await into_thread(people.bob, taking.box, remote, taking.channel_id)
    assert r.status_code == 201, r.text
    message_id = uuid.UUID(r.json()["message_id"])
    assert await takeover.from_outside_message(session, message_id)
    assert not await takeover.from_outside_message(session, uuid.uuid4())
    posted = await _ref(session, r.json()["ref"]["id"])
    assert (posted.ticket_id, posted.message_id_row) == (None, message_id)
    assert posted.message_id == "<m1@example.test>" and posted.space_id == taking.space.id
