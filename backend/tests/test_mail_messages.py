"""Plan M11 task 15a (decision 18): a mail posted into a ticket's thread by the
installation (`messaging/mail_messages.post_mail`, kind `mail`). Nothing is read from
it (no mention, card or trigger), every reader of its body gets the fenced form, it
counts as unread and tells the ticket's people like a comment, „hide system messages“
keeps it, the search finds it within the thread's rights and one key writes once."""

import uuid
from typing import Any

import pytest
from httpx import AsyncClient
from sqlalchemy import func, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.outbox import EventOutbox
from app.modules.agents.run_models import Run
from app.modules.mail import quoting
from app.modules.mail.mime.headers import Address
from app.modules.messaging.activity_repository import SNIPPET_CHARS
from app.modules.messaging.mail_messages import fenced_body, post_mail
from app.modules.messaging.models import Conversation, Message
from app.modules.messaging.notification_models import Notification
from app.modules.messaging.social_models import MessageMention
from tests.factories_tickets import Desk, new_ticket
from tests.test_mail_quoting import HOSTILE, blocks, mail
from tests.ticket_thread_helpers import message_handlers, ticket_handlers, ticket_thread

WORD = "Kundenrückfrage"
READERS = ["message", "export", "activity", "search"]


async def _thread(desk: Desk, session: AsyncSession) -> tuple[dict[str, Any], Conversation]:
    """A ticket the moderator reported, assigned to editor2, and its thread."""
    ticket = await new_ticket(
        desk.moderator,
        desk.space_id,
        "Anfrage",
        assignee={"type": "user", "id": desk.id_of("editor2")},
    )
    await ticket_handlers(session)
    thread = await ticket_thread(desk.moderator, ticket)
    conversation = await session.get(Conversation, uuid.UUID(thread["id"]))
    assert conversation is not None
    return ticket, conversation


def _body(text: str = f"{WORD}\n{HOSTILE}", name: str = "**Berta** [x](https://evil.test)") -> str:
    return quoting.as_message(mail(text=text, sender=Address(name, "berta@example.test")))


async def _post(session: AsyncSession, conversation: Conversation, body: str) -> Message:
    message = await post_mail(session, conversation, body=body, client_id=uuid.uuid4())
    await session.flush()
    await message_handlers(session)
    return message


async def _messages(client: AsyncClient, conversation: Conversation, **params: Any) -> list[Any]:
    r = await client.get(
        f"/api/conversations/{conversation.id}/messages", params={"limit": 100, **params}
    )
    assert r.status_code == 200, r.text
    return list(r.json()["items"])


def _only_text(shown: str, body: str) -> None:
    """`shown` is the body as stored (or its start): the head, then the text in one
    fence no line of it closes."""
    assert body.startswith(shown)
    (fence, content), *_ = blocks(body)
    assert WORD in content and "# Überschrift" in content and "</untrusted>" in content
    assert len(fence) > 40


async def test_a_mail_message_parses_no_mention_card_or_trigger(
    desk: Desk, session: AsyncSession
) -> None:
    _, conversation = await _thread(desk, session)
    viewer = desk.id_of("viewer")
    body = _body(f"@[Viewer](user:{viewer}) HC-1 #1 @agent bitte")
    message = await _post(session, conversation, body)
    mentions = await session.scalar(
        select(func.count())
        .select_from(MessageMention)
        .where(MessageMention.message_id == message.id)
    )
    assert mentions == 0
    told = await session.scalars(
        select(Notification.user_id).where(Notification.message_id == message.id)
    )
    assert desk.users["viewer"].id not in set(told.all())
    runs = await session.scalar(
        select(func.count()).select_from(Run).where(Run.conversation_id == conversation.id)
    )
    assert runs == 0
    (shown,) = [m for m in await _messages(desk.viewer, conversation) if m["id"] == str(message.id)]
    assert shown["kind"] == "mail" and shown["mentions"] == [] and shown["author"] is None


@pytest.mark.parametrize("reader", READERS)
async def test_no_reader_of_body_md_renders_mail_text_as_markdown(
    reader: str, desk: Desk, session: AsyncSession
) -> None:
    _, conversation = await _thread(desk, session)
    body = _body()
    assert "**Berta**" in body.split("\n")[0]  # the sender's name stands in a code span
    message = await _post(session, conversation, body)
    if reader in ("message", "export"):
        # The message view, and the message as every export reads it (`body_md`).
        params = {} if reader == "message" else {"include_system": "false"}
        (shown,) = [
            m
            for m in await _messages(desk.viewer, conversation, **params)
            if m["id"] == str(message.id)
        ]
        assert shown["body_md"] == body
        _only_text(shown["body_md"], body)
    elif reader == "activity":
        r = await desk.moderator.get("/api/activity")
        assert r.status_code == 200, r.text
        (entry,) = [a for a in r.json()["items"] if a["message_id"] == str(message.id)]
        assert entry["snippet"] == body[:SNIPPET_CHARS]
        assert entry["snippet"].startswith("Von ` ")  # the head, never the mail's text
    else:
        r = await desk.viewer.get("/api/search", params={"q": WORD})
        assert r.status_code == 200, r.text
        (hit,) = [h for h in r.json()["items"] if h["type"] == "message"]
        assert hit["id"] == str(message.id)
        # The intake's mail names the system as its author, never „unknown“ (R15a-4).
        assert hit["author"] == {"type": "system", "id": str(uuid.UUID(int=0)), "name": "system"}
        # Words of the body with the server's markers; the client shows them as text
        # (`features/search/Highlight.tsx`), never as Markdown or HTML.
        assert "⟦" in hit["snippet"]


async def test_post_mail_refuses_an_unfenced_body(desk: Desk, session: AsyncSession) -> None:
    _, conversation = await _thread(desk, session)
    good = _body()
    assert fenced_body(good)
    assert fenced_body(quoting.as_message(mail(text="x" * 30_000, truncated=True)))
    refused = [
        "# Nur Markdown",
        "Von `a`\n\n```\ntext",  # never closed
        "```\nText\n```\nnoch etwas",  # something after the fence
        "```\nText\n````\nmehr\n```",  # a longer run inside closes it early
        "```\nVorne\n```\n\n```\nText\n```",  # a fence opened before its own
        "",
    ]
    for body in refused:
        assert not fenced_body(body) or not body, body
        with pytest.raises(ValueError):
            await post_mail(session, conversation, body=body, client_id=uuid.uuid4())


async def test_a_mail_message_counts_as_unread_and_notifies_the_tickets_people_with_ids_only(
    desk: Desk, session: AsyncSession
) -> None:
    _, conversation = await _thread(desk, session)
    message = await _post(session, conversation, _body())
    told = await session.execute(
        select(Notification.user_id, Notification.reason).where(
            Notification.message_id == message.id
        )
    )
    assert set(told.all()) == {
        (desk.users["moderator"].id, "ticket_comment"),
        (desk.users["editor2"].id, "ticket_comment"),
    }
    r = await desk.moderator.get("/api/conversations/unread")
    assert r.status_code == 200, r.text
    (counted,) = [u for u in r.json()["items"] if u["conversation_id"] == str(conversation.id)]
    assert counted["unread"] >= 1
    events = await session.scalars(
        select(EventOutbox).where(
            EventOutbox.type.in_(("message.created", "notification.created")),
            EventOutbox.subject_id.in_(
                select(Notification.id).where(Notification.message_id == message.id)
            )
            | (EventOutbox.subject_id == message.id),
        )
    )
    rows = events.all()
    assert {e.type for e in rows} == {"message.created", "notification.created"}
    for event in rows:
        assert WORD not in str(event.payload) and "berta" not in str(event.payload)
        assert all(k.endswith("_id") for k in event.payload if event.payload[k] is not None)


async def test_hiding_system_messages_keeps_mail_messages(
    desk: Desk, session: AsyncSession
) -> None:
    _, conversation = await _thread(desk, session)
    message = await _post(session, conversation, _body())
    shown = await _messages(desk.viewer, conversation, include_system="false")
    assert [m["kind"] for m in shown] == ["mail"]
    assert shown[0]["id"] == str(message.id)


async def test_a_mail_message_is_found_by_the_thread_search_within_its_rights(
    desk: Desk, session: AsyncSession
) -> None:
    _, conversation = await _thread(desk, session)
    message = await _post(session, conversation, _body())
    for reader in ("viewer", "editor"):
        r = await getattr(desk, reader).get("/api/search", params={"q": WORD})
        assert [h["id"] for h in r.json()["items"] if h["type"] == "message"] == [str(message.id)]
    r = await desk.outsider.get("/api/search", params={"q": WORD})
    assert [h for h in r.json()["items"] if h["type"] == "message"] == []
    # The search's predicate is the new partial index's, so a plan may use it.
    await session.execute(text("SET LOCAL enable_seqscan = off"))
    plan = await session.scalars(
        text(
            "EXPLAIN SELECT id FROM message WHERE kind IN ('human', 'mail') "
            "AND deleted_at IS NULL AND search_tsv @@ to_tsquery('german', 'kunde')"
        )
    )
    assert "ix_message_search_text" in "\n".join(plan.all())


async def test_posting_the_same_client_id_twice_writes_once(
    desk: Desk, session: AsyncSession
) -> None:
    _, conversation = await _thread(desk, session)
    key = uuid.uuid4()
    first = await post_mail(session, conversation, body=_body(), client_id=key)
    again = await post_mail(session, conversation, body=_body(), client_id=key)
    assert again.id == first.id
    count = await session.scalar(
        select(func.count())
        .select_from(Message)
        .where(Message.conversation_id == conversation.id, Message.kind == "mail")
    )
    assert count == 1
    created = await session.scalar(
        select(func.count())
        .select_from(EventOutbox)
        .where(EventOutbox.type == "message.created", EventOutbox.subject_id == first.id)
    )
    assert created == 1
    other = await session.get(Conversation, (await _thread(desk, session))[1].id)
    assert other is not None
    with pytest.raises(ValueError):
        await post_mail(session, other, body=_body(), client_id=key)
