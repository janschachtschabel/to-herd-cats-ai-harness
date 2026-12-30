"""`send_mail(draft_id)` (plan M11 decision 19, writing part; task 19): level 4,
writing, never looser than `confirm` (`floor`): a call waits for the person's release of
exactly this draft, in an automation's run its owner's; but from a mailbox open to it
(`mailbox.agents_send`) an agent that works on its own sends without one
(`outside_sending.on_its_own`; Jan, 30 Dec 2026), but only a draft it wrote itself for
this person and nobody changed since, and to one address at most `SAME_RECIPIENT` a day
(`_unasked`). Through the host's two transactions around the provider
(`ToolSpec.outside`, `agents/outside_step.py`, a sending tool: `OutsideTool.begin`).

- `prepare` (first transaction, before any card): the draft of a mailbox the run may
  write to (`AgentMail.writable`, as `draft_mail`; anything else answers like an
  unknown id), no draft read, the draft `draft` (sending, sent, failed, unknown or
  discarded is a tool error) with at least one recipient. What the run read must be
  allowed to `external` (`sends_words`, decision 22: checked by the host first).
- The release binds the draft at its `version` and its mailbox at its `route_version`
  (`send_subjects`): a draft changed since, or a mailbox with another server or access,
  makes it stale and nothing goes out. The person asked reads the mail through
  `GET /api/approvals/{id}` (`mail/approval_view.py`); the card names the tool only.
  Releasing needs `mail.send` in a team mailbox's space (`ToolSpec.action`), her own
  mailbox only its owner (`approvals/shown.may_release`).
- `begin` (released, same transaction): `sending.begin(..., by=None,
  route_version=)`: the draft's lock, state, version, the mailbox's backoff and the
  mailbox's limits (`HERD_MAIL_SEND_PER_DAY`, `SEND_LIMIT`), all as for a person's
  send; a refusal is the result. The draft turns `sending`, and the host writes
  `UNKNOWN` as the call's entry before anything goes out, so a lost worker never sends
  twice (the draft then reads `unknown`; only a person sends it again).
- `call`: `transmitting.transmit` with no transaction open; `settle`, right after it
  in a transaction of its own whatever became of the run (review M11 R19M-1):
  `sending.finish(..., by=None, run=)` (audited `mail.sent` as the system with the
  run's and the agent's ids and a count, R19M-8; a person's own mailbox's draft
  announced to her, R19M-6), counted in `herd_mail_sends_total` once committed
  (`settled`, R19M-7); `record` words the outcome. A run begins at most
  `HERD_MAIL_MAX_SENDS_PER_RUN` (5) sends, refused ones too. Nothing of the mail is
  in the result."""

import uuid
from collections import Counter
from dataclasses import dataclass

from pydantic import BaseModel, ConfigDict
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.authorship import Authorship
from app.core.config import get_settings
from app.core.errors import AppError
from app.core.principal import Principal, PrincipalType
from app.modules.agents.run_repository import RunRepository
from app.modules.agents.toolbox.base import Prepared, RunRef, Subject, ToolContext
from app.modules.agents.toolbox.mail_writing import SOURCE, mail_for
from app.modules.agents.toolbox.writing import DRAFTS, drafts_read, refusal, refused
from app.modules.mail import ai_switch, draft_reach, metrics, sending
from app.modules.mail.draft_models import DraftState, MailDraft, state_at
from app.modules.mail.draft_repository import DraftRepository
from app.modules.mail.repository import MailboxRepository
from app.modules.mail.transmitting import Outcome, Refused, Sendable, Sent, transmit, word_of
from app.runtime.loop import ToolResult

FAMILY = "mail_send"
SAME_RECIPIENT = 3  # mails of agents a day to one address that nobody released
NOT_FOUND = "No such draft you may send here."
NOT_OPEN = "mail.draft_not_open"
EXHAUSTED = (
    "mail.sends_exhausted: this run has sent {limit} mails, the most one run may. "
    "Nothing was sent; tell the person."
)
UNKNOWN = (
    "mail.send_outcome_unknown: this mail was handed on for sending, but how it ended "
    "was never recorded (the work was interrupted or took too long). It may have gone "
    "out. It was not sent again: never draft or send it again yourself; tell the "
    "person, who sees the draft's state in the mail view."
)


def sends_limit() -> int:
    return get_settings().mail_max_sends_per_run


class SendMailArgs(BaseModel):
    model_config = ConfigDict(extra="forbid")

    draft_id: uuid.UUID


@dataclass(frozen=True, slots=True)
class SendPrepared(Prepared):
    draft_id: uuid.UUID
    version: int  # the draft's, as released
    route_version: int  # its mailbox's, as released
    unasked: bool  # may go out without a release (`_unasked`)


def may_go_unasked(prepared: SendPrepared) -> bool:
    return prepared.unasked


async def prepare_send(ctx: ToolContext, args: SendMailArgs) -> SendPrepared | ToolResult:
    draft = await DraftRepository(ctx.session, ctx.run.org_id).get(args.draft_id)
    box = None if draft is None else await (await mail_for(ctx)).writable(draft.mailbox_id)
    if draft is None or box is None:
        return refusal(SOURCE, NOT_FOUND)
    if await drafts_read(ctx):
        return refusal(SOURCE, DRAFTS)
    state = state_at(draft, draft_reach.CLOCK.now())
    if state != DraftState.DRAFT:
        return refused(SOURCE, NOT_OPEN, {"state": state.value})
    if not draft.to and not draft.cc:
        return refused(SOURCE, sending.MISSING)
    in_space = box.space_id is not None
    unasked = ai_switch.open_to_agents(box) and await _unasked(ctx, draft)
    return SendPrepared(in_space, draft.id, draft.version, box.route_version, unasked)


async def _unasked(ctx: ToolContext, draft: MailDraft) -> bool:
    """Whether the draft is this agent's own work for this very person, as it wrote it,
    and none of its recipients got `SAME_RECIPIENT` mails of agents within a day (two
    machines answering each other stop there); any other waits for the release."""
    mine = draft.author_type == PrincipalType.AGENT and draft.author_id == ctx.run.agent_id
    if not mine or draft.version != 1 or draft.run_id is None:
        return False
    wrote = await RunRepository(ctx.session, ctx.run.org_id).get(draft.run_id)
    if wrote is None or wrote[0].user_id != ctx.run.user_id:
        return False
    since = draft_reach.CLOCK.now() - sending.DAY
    mailed = await DraftRepository(ctx.session, ctx.run.org_id).agents_mailed(
        draft.mailbox_id, since
    )
    had = Counter(address.casefold() for address in mailed)
    return all(had[p["address"].casefold()] < SAME_RECIPIENT for p in (*draft.to, *draft.cc))


async def send_subjects(ctx: ToolContext, args: SendMailArgs) -> list[Subject] | None:
    """The draft at its version and its mailbox at its `route_version`, in the
    mailbox's space (none for a person's own); a draft gone counts as changed."""
    org_id = ctx.run.org_id
    draft = await DraftRepository(ctx.session, org_id).get(args.draft_id)
    box = (
        None
        if draft is None
        else await MailboxRepository(ctx.session, org_id).get(draft.mailbox_id)
    )
    if draft is None or box is None:
        return [Subject("mail_draft", args.draft_id, -1, None)]
    return [
        Subject("mail_draft", draft.id, draft.version, box.space_id),
        Subject("mailbox", box.id, box.route_version, box.space_id),
    ]


async def begin_send(ctx: ToolContext, prepared: SendPrepared) -> Sendable | ToolResult:
    try:
        return await sending.begin(
            ctx.session,
            ctx.run.org_id,
            prepared.draft_id,
            prepared.version,
            by=None,
            route_version=prepared.route_version,
            run=_run(ctx.run),
            unasked=not ctx.released,
        )
    except AppError as refusal_:
        return refused(SOURCE, refusal_.code)


async def call_send(sendable: Sendable) -> Outcome:
    return await transmit(sendable)


def _run(run: RunRef) -> Authorship:
    return Authorship(Principal.agent(run.agent_id), run.id)


async def settle_send(
    session: AsyncSession, run: RunRef, sendable: Sendable, outcome: Outcome
) -> None:
    await sending.finish(session, run.org_id, sendable, outcome, by=None, run=_run(run))


def settled_send(outcome: Outcome) -> None:
    metrics.sent(word_of(outcome))


async def record_send(ctx: ToolContext, sendable: Sendable, outcome: Outcome) -> ToolResult:
    attrs = {"draft": str(sendable.draft_id)}
    if isinstance(outcome, Sent):
        copy = " (its copy could not be filed in the sent folder)" if outcome.copy_code else ""
        return ToolResult(SOURCE, f"Sent: the mail went out{copy}.", attrs)
    if isinstance(outcome, Refused):
        text = f"Refused ({outcome.code}): nothing went out. Tell the person."
        return ToolResult(SOURCE, text, attrs, failed=True)
    text = (
        f"Outcome unknown ({outcome.code}): the mail may have gone out. Never send it "
        "again yourself; tell the person."
    )
    return ToolResult(SOURCE, text, attrs, failed=True)
