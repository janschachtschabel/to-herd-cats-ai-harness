"""The private path of `mail.changed` (plan M11 decision 25, review M11 R16-5, I1): a
mail taken over, a draft written and sent from a team mailbox and a mailbox changed
leave only ids in the outbox and in the live payload and frame, never an address, a
label, a subject or any content."""

import json

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.outbox import Event, EventOutbox
from app.modules.mail import live
from tests.factories_dms import People
from tests.factories_drafts import draft_url, make_draft, send
from tests.factories_mail import PrivateMail, private_mail
from tests.factories_mailboxes import MAILBOXES
from tests.factories_takeover import (
    Taking,
    _mail_stubs,
    mail_egress,
    mail_stubs,
    mailing,
    secret_key,
    take_ticket,
    taking,
)

__all__ = ["_mail_stubs", "mail_egress", "mail_stubs", "mailing", "private_mail", "secret_key"]
__all__ += ["taking"]

LABEL = "Vertrauliche Personalpost"


async def test_mail_changed_carries_ids_only(
    people: People, taking: Taking, private_mail: PrivateMail, session: AsyncSession
) -> None:
    box = taking.box
    r = await people.alice.patch(f"{MAILBOXES}/{box.id}", json={"label": LABEL, "version": 1})
    assert r.status_code == 200, r.text
    remote_id = private_mail.put(box.imap.state.box)
    await take_ticket(people.bob, box, remote_id, taking.space.id)
    draft = await make_draft(
        people.bob,
        box.id,
        subject=private_mail.subject,
        text=private_mail.text,
        to=[{"name": "Geheim", "address": private_mail.sender}],
    )
    sent = await send(people.bob, draft)
    assert sent["state"] == "sent", sent
    rows = list(await session.scalars(select(EventOutbox).where(EventOutbox.type == live.CHANGED)))
    assert len(rows) >= 6  # connected, changed, taken, made, sending, sent
    forbidden = [*private_mail.words, LABEL, box.box["address"], "Geheim"]
    for row in rows:
        event = live.live_event(Event.of(row))
        assert event is not None
        texts = [json.dumps(row.payload), event.payload(), event.frame().decode()]
        for text in texts:
            assert not any(word in text for word in forbidden), (text, draft_url(draft["id"]))
