"""The mail tools of a run (plan M11 decisions 19 and 20, J6, J7; task 18):
`search_mail(mailbox_id, query)` (without a query the newest mails) and
`read_mail(mailbox_id, remote_id, part)`, level 1, reading, through the
host's two transactions (`ToolSpec.outside`, `agents/outside_step.py`):
the provider is asked with no transaction open.

Which mailboxes exist for a run is `mail/agent_access.py`'s one rule: the asking
person's own personal mailboxes she opened to her agents, only alone with her or in her
own automation, while her personal space's policy admits the run's data location;
never a team mailbox. Anything else answers like an unknown id. Each call counts
against her own limit of the inbox (`inbox.count`, 120 in 10 minutes), waits out the
mailbox's backoff like her own reading and writes its outcome back to it
(`backoff.after_call`); the run asks mail at most `HERD_MAIL_MAX_READS_PER_RUN` times.

What a call read marks the run three ways: personal (`Reads.personal`: what it then
writes anywhere but her DM alone with the agent waits for her release), her personal
space in `Reads.own_spaces` (its policy keeps counting) and „von außen“
(`outside_mark.note`: a stranger may have written it). Results are framed
`<untrusted source="mail">` by the loop; at most `MAX_CHARS` (50,000) characters of a
mail's text reach the model, in parts that fit the loop's cut with their head
(`mail_view.py`, review R18-2), attachments by name, type and size alone; the result
names the mail's `message_id` (for a draft's reply, task 19). Nothing of a mail
goes into a log, an outbox event or a metric (codes only)."""

import uuid
from dataclasses import dataclass
from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from app.core.config import get_settings
from app.core.errors import AppError
from app.modules.agents import outside_mark
from app.modules.agents.own_things import person_of
from app.modules.agents.toolbox.base import Prepared, ToolContext
from app.modules.agents.toolbox.mail_view import MAX_CHARS, MAX_PARTS, OWN, parts_of
from app.modules.mail import agent_access, backoff, inbox, remote_ids
from app.modules.mail.access import MailboxRef
from app.modules.mail.agent_access import AgentMail
from app.modules.mail.mime.reading import ReadMail
from app.modules.mail.mime_bounded import MailBusy
from app.modules.mail.provider import Access, Listing, MailFailed
from app.modules.mail.providers import provider_for
from app.runtime.loop import ToolResult

SOURCE = "mail"
FAMILY = "mail"
HITS = 20
NOT_FOUND = "No such mailbox or mail (or not open to agents)."
NONE_OPEN = (
    "No mailbox is open to agents here: only the person's own mailbox, where she "
    "switched it on, alone with her or in her own automation."
)
__all__ = ["MAX_CHARS", "MAX_PARTS", "NOT_FOUND", "NONE_OPEN", "OWN"]

RemoteId = Annotated[str, StringConstraints(min_length=1, max_length=200)]


def reads_limit() -> int:
    return get_settings().mail_max_reads_per_run


class SearchMailArgs(BaseModel):
    model_config = ConfigDict(extra="forbid")

    mailbox_id: uuid.UUID | None = None
    # None: the newest mails of the inbox.
    query: Annotated[str, StringConstraints(min_length=1, max_length=200)] | None = None


class ReadMailArgs(BaseModel):
    model_config = ConfigDict(extra="forbid")

    mailbox_id: uuid.UUID
    remote_id: RemoteId
    part: Annotated[int, Field(ge=1, le=MAX_PARTS)] = 1


@dataclass(frozen=True, slots=True)
class MailPrepared(Prepared):
    ref: MailboxRef
    access: Access
    person_id: uuid.UUID
    began: datetime  # the moment the backoff was asked (`backoff.after_call(began=)`)
    asked: str  # the search text ("": the newest mails), or the mail's remote id
    part: int = 1


@dataclass(frozen=True, slots=True)
class Failed:
    code: str
    failure: MailFailed | None  # what the backoff learns (None: the gate was busy)


async def _mail(ctx: ToolContext) -> AgentMail:
    own = await person_of(ctx)
    return await agent_access.for_call(ctx.session, ctx.actor, ctx.location, own_person=own)


def _refused(code: str) -> ToolResult:
    return ToolResult(SOURCE, f"Refused: {code}", failed=True)


async def _open(
    ctx: ToolContext, mail: AgentMail, mailbox_id: uuid.UUID
) -> tuple[MailboxRef, Access, datetime] | ToolResult:
    """Counted, not backing off, its access built (the first transaction)."""
    if await mail.find(mailbox_id) is None:
        return ToolResult(SOURCE, NOT_FOUND, failed=True)
    try:
        await inbox.count(ctx.session, ctx.actor)
        began = inbox.CLOCK.now()
        await backoff.before_call(ctx.session, mailbox_id, began)
    except AppError as refused:
        return _refused(refused.code)
    reached = await mail.access(mailbox_id)
    if isinstance(reached, str):
        return _refused(reached)
    return reached.ref, reached.access, began


async def prepare_search(ctx: ToolContext, args: SearchMailArgs) -> MailPrepared | ToolResult:
    mail = await _mail(ctx)
    try:
        text = remote_ids.search_text(args.query) if args.query is not None else ""
    except AppError as refused:
        return _refused(refused.code)
    mailbox_id = args.mailbox_id
    if mailbox_id is None:
        boxes = await mail.mailboxes()
        if not boxes:
            return ToolResult(SOURCE, NONE_OPEN, failed=True)
        if len(boxes) > 1:  # name one: nothing is asked
            await _mark_hers(ctx, mail)  # their labels are her addresses (review R18-3)
            lines = [f"- mailbox id={b.mailbox_id} label={b.label!r}" for b in boxes]
            return ToolResult(SOURCE, "Name one mailbox:\n" + "\n".join(lines), failed=True)
        mailbox_id = boxes[0].mailbox_id
    opened = await _open(ctx, mail, mailbox_id)
    if isinstance(opened, ToolResult):
        return opened
    ref, access, began = opened
    return MailPrepared(False, ref, access, ctx.run.user_id, began, text)


async def prepare_read(ctx: ToolContext, args: ReadMailArgs) -> MailPrepared | ToolResult:
    mail = await _mail(ctx)
    box = await mail.find(args.mailbox_id)
    if box is None:
        return ToolResult(SOURCE, NOT_FOUND, failed=True)
    opened = await _open(ctx, mail, args.mailbox_id)
    if isinstance(opened, ToolResult):
        return opened
    ref, access, began = opened
    try:
        remote_id = remote_ids.of_kind(ref.kind, args.remote_id)
    except AppError:
        return ToolResult(SOURCE, NOT_FOUND, failed=True)
    return MailPrepared(False, ref, access, ctx.run.user_id, began, remote_id, args.part)


async def call_search(prepared: MailPrepared) -> Listing | Failed:
    provider = provider_for(prepared.ref.kind)
    try:
        return await inbox.asking(
            prepared.ref,
            prepared.person_id,
            "search" if prepared.asked else "list",
            lambda: (
                provider.search(prepared.access, prepared.asked, None, HITS)
                if prepared.asked
                else provider.list_inbox(prepared.access, None, HITS)
            ),
        )
    except MailFailed as failed:
        return Failed(failed.code, failed)
    except MailBusy as busy:
        return Failed(busy.code, None)


async def call_read(prepared: MailPrepared) -> ReadMail | Failed:
    try:
        return await inbox.read_for(
            prepared.ref, prepared.access, prepared.asked, person_id=prepared.person_id
        )
    except MailFailed as failed:
        return Failed(failed.code, failed)
    except MailBusy as busy:
        return Failed(busy.code, None)


async def _mark_hers(ctx: ToolContext, mail: AgentMail) -> None:
    """What the run got is hers alone (`personal_mark.py`): the run is personal and her
    personal space's policy keeps counting (`Reads.own_spaces`)."""
    ctx.reads.personal = True
    own_space = await mail.personal_space()
    if own_space is not None:
        ctx.reads.own_spaces.add(own_space)


async def _settled(
    ctx: ToolContext, prepared: MailPrepared, outcome: object
) -> AgentMail | ToolResult:
    """The outcome written to the mailbox's backoff; the mailbox still open to the run
    (her switch, her rights, the policy, as they are now)."""
    ref = prepared.ref
    if not (isinstance(outcome, Failed) and outcome.failure is None):
        failure = outcome.failure if isinstance(outcome, Failed) else None
        await backoff.after_call(
            ctx.session,
            ref.id,
            failure,
            inbox.CLOCK.now(),
            route_version=ref.route_version,
            began=prepared.began,
        )
    if isinstance(outcome, Failed):
        return _refused(outcome.code)
    mail = await _mail(ctx)
    if await mail.find(ref.id) is None:
        return ToolResult(SOURCE, NOT_FOUND, failed=True)
    await _mark_hers(ctx, mail)
    outside_mark.note(ctx.reads)  # a stranger may have written it (decision 20)
    return mail


async def record_search(ctx: ToolContext, prepared: MailPrepared, outcome: object) -> ToolResult:
    settled = await _settled(ctx, prepared, outcome)
    if isinstance(settled, ToolResult):
        return settled
    assert isinstance(outcome, Listing)
    if not outcome.items:
        return ToolResult(SOURCE, OWN + "\n\nNo mail found.", {"mailbox": str(prepared.ref.id)})
    lines = [OWN, ""]
    for item in outcome.items[:HITS]:
        head = item.head
        at = head.date or item.date
        when = at.isoformat() if at is not None else "-"
        lines.append(
            f"- mail remote_id={item.remote_id} message_id={head.message_id or '-'} "
            f"from={head.sender.shown()!r} date={when} subject={head.subject!r}"
            + (" [attachments]" if head.has_attachments else "")
        )
    return ToolResult(SOURCE, "\n".join(lines), {"mailbox": str(prepared.ref.id)})


async def record_read(ctx: ToolContext, prepared: MailPrepared, outcome: object) -> ToolResult:
    settled = await _settled(ctx, prepared, outcome)
    if isinstance(settled, ToolResult):
        return settled
    assert isinstance(outcome, ReadMail)
    parts = parts_of(outcome, prepared.asked)
    if prepared.part > len(parts):
        return ToolResult(SOURCE, f"The mail has {len(parts)} parts.", failed=True)
    return ToolResult(SOURCE, parts[prepared.part - 1], {"mailbox": str(prepared.ref.id)})
