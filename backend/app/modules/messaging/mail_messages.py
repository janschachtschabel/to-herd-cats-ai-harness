"""A mail posted into a conversation by the installation (plan M11 decision 18, task
15a): the one way a message of kind `mail` is written. The mail intake (task 15b)
posts a customer's answer into its ticket's thread with it.

`post_mail(session, conversation, *, body, client_id)`:

- The body is always `mail/quoting.as_message(mail)`: a head line, the subject and the
  mail's text in a fence no line of it closes (cut with `CUT_NOTE` after the fence).
  A body that does not end in a closed fence is refused (`ValueError`), so every
  reader of `body_md` (the message view, the activity's preview, the search snippet,
  an export) shows a stranger's words as text.
- No author: `author_type` `system`, `author_id` null, as a timeline entry. Nothing is
  read from it: no mention, no ticket card, no agent trigger (the person's path,
  `MessageService.post`, is not taken).
- Idempotent by `client_id` (unique among system-authored messages): the same key
  again writes nothing and returns the first message; a key used elsewhere is a
  `ValueError`.
- It counts as unread and its `message.created` event (ids only, not flagged
  `system`) tells the ticket's people like a comment (`notify_on_message`, reason
  `ticket_comment`).

In the caller's transaction; the caller decided that the conversation takes it."""

import re
import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.actor import Actor
from app.core.models_base import utcnow
from app.core.outbox import emit
from app.core.principal import Principal, SystemRole
from app.modules.mail.quoting import CUT_NOTE
from app.modules.messaging.models import MAX_BODY_CHARS, Conversation, Message, MessageKind
from app.modules.messaging.thread_repository import ThreadRepository

_FENCE = re.compile(r"`{3,}")
_OPENS = re.compile(r" {0,3}(`{3,}|~{3,})")


def fenced_body(body: str) -> bool:
    """Whether `body` ends in a closed fence (before an optional `CUT_NOTE`) that
    holds everything after its opening line, and no line before it opens a fence."""
    lines = body.split("\n")
    if lines[-1] == CUT_NOTE and len(lines) >= 2 and lines[-2] == "":
        lines = lines[:-2]
    fence = lines[-1]
    if len(lines) < 2 or not _FENCE.fullmatch(fence):
        return False
    try:
        opening = len(lines) - 2 - lines[-2::-1].index(fence)
    except ValueError:
        return False
    inside = "\n".join(lines[opening + 1 : -1])
    if any(len(run) >= len(fence) for run in re.findall(r"`+", inside)):
        return False
    return not any(_OPENS.match(line) for line in lines[:opening])


async def post_mail(
    session: AsyncSession, conversation: Conversation, *, body: str, client_id: uuid.UUID
) -> Message:
    if not body.strip() or len(body) > MAX_BODY_CHARS or "\x00" in body:
        raise ValueError("a mail message's body")
    if not fenced_body(body):
        raise ValueError("a mail message's text stands in a closed fence")
    repo = ThreadRepository(session, conversation.org_id)
    message = await repo.add_system(conversation, client_id, body, utcnow(), kind=MessageKind.MAIL)
    if message is None:
        first = await repo.system_message(client_id)
        if first is None or (first.kind, first.conversation_id) != (
            MessageKind.MAIL,
            conversation.id,
        ):
            raise ValueError("the client_id is taken")
        return first
    await emit(
        session,
        type="message.created",
        actor=Actor(conversation.org_id, Principal.system(), SystemRole.MEMBER, frozenset()),
        space_id=conversation.space_id,
        subject_type="message",
        subject_id=message.id,
        payload={
            "conversation_id": str(conversation.id),
            "message_id": str(message.id),
            "parent_id": None,
        },
    )
    return message
