"""The conversation tools of level 1 (plan M6 task 4).

- `read_conversation`: the conversation the run answers in, and no other: its
  arguments name no conversation, and the replies it reads must belong to a message
  of that conversation. Read through the messaging service as the person who asked
  sees it (a DM: taking part; a space's conversation: the run's rights there). The
  newest top-level messages, or those before a message, oldest first; or the replies
  to one message. Timeline notices are left out. A space's conversation names its
  space as the source (policy and rights checks of the run cover it); a DM counts as
  the person's own content, as the history does. A message marked personal is shown
  as such and marks the run (`personal_mark.py`; the host journals it with the
  result); an agent's message brings the spaces its run read into the run's
  `own_spaces` (the policy only, re-check RC18-1), or is left out when the run's
  policy refuses them for its connection (`carried.py`, a count in `left_out`), and a
  question the person's chat asked in her name alike (`told.py`); a
  deleted one carries nothing. A mail (the kind `mail`) or a message a person took
  over from one is shown "(from outside)" and marks the run, as an answer of a run
  under that mark does (`outside_mark.py`, plan M11 decision 20). Nothing from before the
  conversation's fresh start (`fresh_start.py`), nor the thread of a message from
  before it (module review M8 4, K3).
- `submit_result`: the run's result. It ends the run (`completed`) with its text as
  the answer; no call after it runs. Recorded like any tool call, so a run taken up
  again after it answers with it once, without a model call.
"""

import uuid
from datetime import datetime
from typing import Annotated, Self

from pydantic import BaseModel, ConfigDict, StringConstraints, field_validator, model_validator

from app.core.errors import NotFound
from app.core.pagination import PageParams
from app.core.principal import PrincipalType
from app.modules.agents import carried, outside_mark, told
from app.modules.agents.ask_repository import AskRepository
from app.modules.agents.outside_mark import OUTSIDE_LINE
from app.modules.agents.personal_mark import PERSONAL_LINE
from app.modules.agents.toolbox.base import NOT_FOUND, ToolContext
from app.modules.messaging.conversation_service import ConversationService
from app.modules.messaging.models import MAX_BODY_CHARS, Conversation, Message, MessageKind
from app.modules.messaging.service import MessageService
from app.modules.messaging.views import MessageView, message_views
from app.runtime.loop import ToolResult

MESSAGES = 30
SHOWN_KINDS = (MessageKind.HUMAN, MessageKind.AGENT, MessageKind.MAIL)  # not the timeline
LEFT_OUT = (
    "- ({count} earlier messages left out: what was read for them may not go to this connection)"
)


class ReadConversationArgs(BaseModel):
    model_config = ConfigDict(extra="forbid")

    before: uuid.UUID | None = None
    replies_to: uuid.UUID | None = None

    @model_validator(mode="after")
    def _either(self) -> Self:
        if self.before is not None and self.replies_to is not None:
            raise ValueError("before or replies_to, not both")
        return self


class SubmitResultArgs(BaseModel):
    model_config = ConfigDict(extra="forbid")

    text: Annotated[str, StringConstraints(min_length=1, max_length=MAX_BODY_CHARS)]

    @field_validator("text")
    @classmethod
    def _not_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("not only spaces")
        return value


async def read_conversation(ctx: ToolContext, args: ReadConversationArgs) -> ToolResult:
    messages = MessageService(ctx.session)
    params = PageParams(limit=MESSAGES)
    try:
        conversation = await ConversationService(ctx.session).get(
            ctx.actor, ctx.run.conversation_id
        )
        if args.replies_to is not None:
            parent, where = await messages.readable(ctx.actor, args.replies_to)
            if (
                where.id != conversation.id
                or parent.parent_id is not None
                or _before(parent, conversation.fresh_start_at)
            ):  # a thread under a message from before a fresh start is from before
                return ToolResult("conversation", NOT_FOUND)
            rows = (await messages.replies(ctx.actor, parent.id, params)).items
        else:
            page = await messages.list(ctx.actor, conversation.id, params, before=args.before)
            rows = list(reversed(page.items))
    except NotFound:
        return ToolResult("conversation", NOT_FOUND)
    return await shown(ctx, conversation, rows)


async def shown(ctx: ToolContext, conversation: Conversation, rows: list[Message]) -> ToolResult:
    """The messages as the run may be given them (this module's rules), noted in what it
    read."""
    fresh = conversation.fresh_start_at  # nothing from before a fresh start (H2)
    kept = [m for m in rows if m.kind in SHOWN_KINDS and not _before(m, fresh)]
    found = await message_views(ctx.session, ctx.actor, kept)
    runs = _runs(found) - {ctx.run.id}
    judged = await carried.judge(ctx.session, ctx.run.org_id, runs, ctx.location)
    asked = await AskRepository(ctx.session, ctx.run.org_id).questions(
        [v.message.id for v in found if v.message.deleted_at is None]
    )  # what a chat had read when it asked in her name (told.py)
    out = judged.refused | await told.refused(ctx.session, ctx.run.org_id, asked, ctx.location)
    views = [v for v in found if not {_run_of(v.message), v.message.id} & out]  # RC2-18-3
    left_out = len(found) - len(views)
    said = [v.message.id for v in views if v.message.deleted_at is None]
    outside = await outside_mark.mark_messages(ctx.session, ctx.run.org_id, ctx.reads, said)
    if _runs(views) & judged.outside:  # an answer of a run under the outside mark
        outside_mark.note(ctx.reads)
    lines = [_line(v.message, v.author_name, v.message.id in outside) for v in views]
    if left_out:
        lines.append(LEFT_OUT.format(count=left_out))
    if any(v.message.personal for v in views):
        ctx.reads.personal = True
    ctx.reads.own_spaces |= judged.spaces_of(_runs(views))  # their policy (RC18-1)
    await told.note(ctx.session, ctx.run.org_id, ctx.reads, asked - out)
    spaces: frozenset[uuid.UUID] = frozenset()
    if conversation.space_id is not None:
        ctx.reads.spaces.add(conversation.space_id)
        spaces = frozenset({conversation.space_id})
    attrs = {"left_out": str(left_out)} if left_out else {}
    return ToolResult("conversation", "\n".join(lines) or NOT_FOUND, attrs, spaces)


def _run_of(message: Message) -> uuid.UUID | None:
    """The run that wrote the message, if it still says anything (a deleted message
    carries nothing, re-check RC2-18-2)."""
    return message.run_id if message.deleted_at is None else None


def _runs(views: list[MessageView]) -> set[uuid.UUID]:
    return {run for v in views if (run := _run_of(v.message)) is not None}


def _before(message: Message, fresh: datetime | None) -> bool:
    """Whether the message is from before the conversation's fresh start."""
    return fresh is not None and message.created_at <= fresh


def _line(message: Message, author: str | None, outside: bool = False) -> str:
    who = author or ("e-mail" if message.kind == MessageKind.MAIL else "someone")
    if message.author_type == PrincipalType.AGENT:
        who += " (agent)"
    body = message.body_md if message.deleted_at is None else "(deleted)"
    replies = f" [{message.reply_count} replies]" if message.reply_count else ""
    mark = (PERSONAL_LINE if message.personal else "") + (OUTSIDE_LINE if outside else "")
    return f"- {mark}id={message.id} at {message.created_at:%Y-%m-%d %H:%M} {who}{replies}: {body}"


async def submit_result(ctx: ToolContext, args: SubmitResultArgs) -> ToolResult:
    return ToolResult("result", args.text, final=True)
