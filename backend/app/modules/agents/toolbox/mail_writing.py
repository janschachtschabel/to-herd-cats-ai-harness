"""`draft_mail` (plan M11 decision 19, writing part; decisions 20 and 22; task 19):
level 2, proposing, in the step's transaction. A run writes a draft; it never sends
it (`send_mail`, `mail_send_tool.py`, always after the person's release).

- Where: the mailboxes of `mail/agent_access.AgentMail.sendable()`: the asking
  person's own (on the conditions of reading: alone with her or in her own
  automation, her switch on) and team mailboxes of spaces where the run's actor
  holds `mail.send` (her right, held to the agent's role and the run's write scope)
  and whose AI policy admits the run's data location. Anything else answers like an
  unknown id. Without `mailbox_id` and `reply_to_ticket` nothing is written: the
  answer lists them by id and label alone (an own mailbox's label may be her
  address: listing it marks the run as hers, review R18-3). These ids serve the
  writing tools only; no reading tool takes them (J6).
- `reply_to_ticket` (a ticket the run can read): the mailbox and the mail it answers
  come from the ticket's oldest `mail_ref` (its `Message-ID` as `In-Reply-To`, the ref
  as `mail_ref_id`), without reading the mailbox; a ref of no mailbox (or one the run
  may not write to) is `mail.no_origin`, a `mailbox_id` naming another
  `mail.mailbox_mismatch`.
- Checks, before anything is written: what the run read may go to `external`
  (decision 22: the mail is meant to leave), no draft read (drafts are their editors'
  alone), at most `MAX_DRAFTS` (10) a run (`mail_draft.run_id`); a team mailbox
  through `writing.leaks_into` with its space (the leak rule; under the personal mark
  the person's release first); her own needs neither: only she reads it.
- Written through `DraftService.create(..., by=ctx.by, reply=)` (the agent its
  author, the run in `run_id`) in `writing.effect`'s savepoint; the result names the
  draft's id and version, never the mailbox or an address."""

import uuid
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from app.modules.agents.own_things import person_of
from app.modules.agents.read_policy import reads_allowed_at
from app.modules.agents.toolbox.base import Subject, ToolContext
from app.modules.agents.toolbox.ticket_tools import find_ticket
from app.modules.agents.toolbox.writing import (
    DRAFTS,
    drafts_read,
    effect,
    leaks_into,
    refusal,
    refused,
)
from app.modules.ai.models import DataLocation
from app.modules.mail import agent_access
from app.modules.mail.agent_access import AgentMail
from app.modules.mail.draft_models import SUBJECT_MAX, TEXT_MAX
from app.modules.mail.draft_repository import DraftRepository
from app.modules.mail.draft_schemas import DraftIn, DraftPerson
from app.modules.mail.drafts import DraftService, Replying
from app.modules.mail.models import Mailbox
from app.modules.mail.outgoing import MAX_RECIPIENTS
from app.modules.mail.ref_repository import RefRepository
from app.runtime.loop import ToolResult

SOURCE = "mail"
MAX_DRAFTS = 10
NOT_FOUND = "No such mailbox you may write to here (or no such ticket)."
NONE_WRITABLE = "No mailbox you may write to here."
NO_ORIGIN = "mail.no_origin"
MISMATCH = "mail.mailbox_mismatch"
BOTH = "mail.reply_ambiguous"
DRAFTS_EXHAUSTED = (
    f"mail.drafts_exhausted: this run has written {MAX_DRAFTS} drafts, the most one run "
    "may. Nothing was written."
)
POLICY_REFUSED = (
    "policy_blocked: what this run has read may not go outside (the AI policy of a space "
    "read does not allow the data location external), so no mail was drafted."
)
MESSAGE_ID_MAX = 998
Key = Annotated[str, StringConstraints(min_length=1, max_length=40)]


class DraftMailArgs(BaseModel):
    model_config = ConfigDict(extra="forbid")

    mailbox_id: uuid.UUID | None = None
    to: list[DraftPerson] = Field(default_factory=list, max_length=MAX_RECIPIENTS)
    cc: list[DraftPerson] = Field(default_factory=list, max_length=MAX_RECIPIENTS)
    subject: str = Field(default="", max_length=SUBJECT_MAX)
    text: str = Field(default="", max_length=TEXT_MAX)
    in_reply_to: Annotated[str, StringConstraints(max_length=MESSAGE_ID_MAX)] | None = None
    reply_to_ticket: Key | None = None


async def mail_for(ctx: ToolContext) -> AgentMail:
    own = await person_of(ctx)
    return await agent_access.for_call(ctx.session, ctx.actor, ctx.location, own_person=own)


async def _target(
    ctx: ToolContext, mail: AgentMail, args: DraftMailArgs
) -> tuple[Mailbox, Replying | None] | ToolResult | None:
    """The mailbox the draft goes into and what it answers; None: none named."""
    if args.reply_to_ticket is not None:
        if args.in_reply_to is not None:
            return refused(SOURCE, BOTH)
        ticket = await find_ticket(ctx, args.reply_to_ticket)
        if ticket is None:
            return refusal(SOURCE, NOT_FOUND)
        refs = await RefRepository(ctx.session, ctx.run.org_id).of_ticket(ticket.id, None, 1)
        ref = refs[0] if refs else None
        box = None
        if ref is not None and ref.mailbox_id is not None:
            box = await mail.writable(ref.mailbox_id)
        if ref is None or box is None:
            return refused(SOURCE, NO_ORIGIN)
        if args.mailbox_id is not None and args.mailbox_id != box.id:
            return refused(SOURCE, MISMATCH)
        return box, Replying(ref.message_id, ref.id)
    if args.mailbox_id is None:
        return None
    box = await mail.writable(args.mailbox_id)
    if box is None:
        return refusal(SOURCE, NOT_FOUND)
    return box, Replying(args.in_reply_to) if args.in_reply_to is not None else None


async def _listed(ctx: ToolContext, mail: AgentMail) -> ToolResult:
    """What she may write from, by id and label alone; nothing written."""
    boxes = await mail.sendable()
    if not boxes:
        return refusal(SOURCE, NONE_WRITABLE)
    own = {b.mailbox_id for b in await mail.mailboxes()}
    if any(b.mailbox_id in own for b in boxes):  # her labels may be her addresses (R18-3)
        ctx.reads.personal = True
        if (space := await mail.personal_space()) is not None:
            ctx.reads.own_spaces.add(space)
    lines = [f"- mailbox id={b.mailbox_id} {_label(b.label)}" for b in boxes]
    return refusal(SOURCE, "Name the mailbox (mailbox_id):\n" + "\n".join(lines))


def _label(label: str | None) -> str:
    return f"label={label!r}" if label is not None else "(no label)"


async def draft_mail(ctx: ToolContext, args: DraftMailArgs) -> ToolResult:
    if await reads_allowed_at(ctx.session, ctx.run.org_id, ctx.reads, DataLocation.EXTERNAL) in (
        False,
        None,
    ):
        return refusal(SOURCE, POLICY_REFUSED)
    if await drafts_read(ctx):
        return refusal(SOURCE, DRAFTS)
    mail = await mail_for(ctx)
    found = await _target(ctx, mail, args)
    if found is None:
        return await _listed(ctx, mail)
    if isinstance(found, ToolResult):
        return found
    box, reply = found
    if box.space_id is not None and (why := await leaks_into(ctx, box.space_id)):
        return refusal(SOURCE, why)
    if await DraftRepository(ctx.session, ctx.run.org_id).of_run(ctx.run.id) >= MAX_DRAFTS:
        return refusal(SOURCE, DRAFTS_EXHAUSTED)

    async def write() -> ToolResult:
        data = DraftIn(to=args.to, cc=args.cc, subject=args.subject, text=args.text)
        made = await DraftService(ctx.session).create(
            ctx.actor, box.id, data, by=ctx.by, reply=reply
        )
        text = (
            f"Draft saved: draft id={made.id} version={made.version}. Nothing was sent: "
            "send_mail sends it once the person released it."
        )
        return ToolResult(SOURCE, text, {"draft": str(made.id)})

    return await effect(ctx, SOURCE, {}, write)


async def draft_subjects(ctx: ToolContext, args: DraftMailArgs) -> list[Subject] | None:
    """The mailbox the draft goes into, at its `route_version`. None when the call
    writes nothing (no mailbox named: it only lists them; or a refused target): the
    gate lets it run unreleased and the tool answers itself (review M11c RM11C-1)."""
    found = await _target(ctx, await mail_for(ctx), args)
    if found is None or isinstance(found, ToolResult):
        return None
    box = found[0]
    return [Subject("mailbox", box.id, box.route_version, box.space_id)]
