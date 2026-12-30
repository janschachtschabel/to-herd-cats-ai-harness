"""`read_channel` (level 1): a channel's messages, wherever the run answers. An event rule
about messages names the channel, the messages and their threads (`message.posted`); a
run in a DM reads them here, as `read_conversation` reads only its own conversation.

The channel as the run's actor sees it (its scope at the place included) and in a space
AI may read from this connection; a DM, a page's or a ticket's thread, and anything else
answer like an unknown id. What is shown and noted (the personal mark, `outside_mark`,
what an answer rests on) follows `conversation.shown`."""

import uuid

from app.core.errors import NotFound
from app.core.pagination import PageParams
from app.modules.agents.toolbox.base import NOT_FOUND, ToolContext
from app.modules.agents.toolbox.conversation import MESSAGES, ReadConversationArgs, shown
from app.modules.ai.policy_filters import ai_space_ids
from app.modules.messaging.models import ConversationKind
from app.modules.messaging.service import MessageService
from app.modules.messaging.visibility import ConversationReader
from app.modules.spaces.models import Space
from app.runtime.loop import ToolResult


class ReadChannelArgs(ReadConversationArgs):
    channel_id: uuid.UUID


async def read_channel(ctx: ToolContext, args: ReadChannelArgs) -> ToolResult:
    unknown = ToolResult("conversation", NOT_FOUND)
    messages, params = MessageService(ctx.session), PageParams(limit=MESSAGES)
    try:
        channel = await ConversationReader(ctx.session).readable(ctx.actor, args.channel_id)
        if channel.kind != ConversationKind.CHANNEL:
            return unknown
        open_to_ai = ai_space_ids(ctx.run.org_id, ctx.location)
        if await ctx.session.scalar(open_to_ai.where(Space.id == channel.space_id)) is None:
            return unknown
        if args.replies_to is None:
            page = await messages.list(ctx.actor, channel.id, params, before=args.before)
            return await shown(ctx, channel, list(reversed(page.items)))
        root, where = await messages.readable(ctx.actor, args.replies_to)
        if where.id != channel.id or root.parent_id is not None:
            return unknown
        replies = (await messages.replies(ctx.actor, root.id, params)).items
        return await shown(ctx, channel, [root, *replies])
    except NotFound:
        return unknown
