"""The shapes of approvals and questions over HTTP (plan M6 task 7)."""

import uuid
from datetime import datetime
from typing import Annotated, Any, Literal

from pydantic import BaseModel, ConfigDict, StringConstraints

from app.modules.agents.approvals.models import (
    MAX_ANSWER_CHARS,
    MAX_REASON_CHARS,
    Approval,
    ApprovalOutcome,
    ApprovalState,
    QuestionState,
    RunQuestion,
)
from app.modules.agents.approvals.service import Shown
from app.modules.agents.approvals.shown import PAGE_TOOLS
from app.modules.agents.toolbox.base import Effect
from app.modules.agents.toolbox.catalog import CATALOG
from app.modules.mail import approval_view


class ApprovalExternalOut(BaseModel):
    """The external MCP server and tool an approval's call goes to (plan M8 decision
    8); their names are in `summary` ("<server> · <tool>")."""

    server_id: uuid.UUID
    tool_id: uuid.UUID


class ApprovalMailPersonOut(BaseModel):
    name: str
    address: str


class ApprovalMailOut(BaseModel):
    """What a waiting `send_mail` would send (plan M11 task 19), for the person asked:
    the draft in exactly the version the release is bound to, from the mailbox (its
    label and the address it sends from). `stale`: the draft or the mailbox changed
    since (or she may no longer send from it): nothing else is shown, and releasing
    would send nothing."""

    stale: bool
    mailbox_id: uuid.UUID | None = None
    label: str | None = None
    sender: str | None = None
    to: list[ApprovalMailPersonOut] = []
    cc: list[ApprovalMailPersonOut] = []
    subject: str | None = None
    text: str | None = None
    reply: bool = False
    reply_ticket: str | None = None  # the ticket's key whose mail it answers, if she reads it

    @classmethod
    def of(cls, shown: approval_view.Shown | approval_view.Stale) -> "ApprovalMailOut":
        if isinstance(shown, approval_view.Stale):
            return cls(stale=True)
        return cls(
            stale=False,
            mailbox_id=shown.mailbox_id,
            label=shown.label,
            sender=shown.sender,
            to=[ApprovalMailPersonOut(name=p.name, address=p.address) for p in shown.to],
            cc=[ApprovalMailPersonOut(name=p.name, address=p.address) for p in shown.cc],
            subject=shown.subject,
            text=shown.text,
            reply=shown.reply,
            reply_ticket=shown.reply_ticket,
        )


class ApprovalOut(BaseModel):
    """A tool call waiting for (or given) a person's release. `summary`: the tool and
    what the system resolved of the call's arguments (a ticket's key, a status's name,
    the ids of what it changes; never a text the model chose), or for an external
    tool its server and tool; only for the person asked (null for others, module
    review M8 5, L1). `args`: the call's arguments, only for the person asked
    (null for others). `diff_url`: for a page's new content, where that person reads
    the diff against the page as it is now (`GET`), instead of the text. `step` and
    `call_id`: the call it waits for, as the run's journal names it (the step a run
    link points at). `outcome`: what became of the call once released: `ran`, or
    `stale` (what it would change had changed, so nothing ran); null before.
    `reason`: the person's reason for a rejection, and `args`, only for the person
    asked; for everyone else both are null and `redacted` is true (as in the run
    view, review M6 finding 6). `external`: for a call of an external tool (it sends
    `args` to that server once released), else null. `personal`: asked because the
    run carries the asker's personal mark (every release then but a message into its
    DM alone with her): what is released is written (or sent) where others can read
    it now or later (module review M8 2; M8 5, L2). `reads`: the call only reads (a
    catalog tool that writes nothing); under the mark its card says so instead of
    that others can read what is released. `mail`: for a waiting `send_mail`, the
    mail it would send, only for the person asked (`ApprovalMailOut`); else null."""

    id: uuid.UUID
    run_id: uuid.UUID
    conversation_id: uuid.UUID
    message_id: uuid.UUID | None
    step: int
    call_id: str
    tool: str
    summary: str | None
    state: ApprovalState
    outcome: ApprovalOutcome | None
    addressed_to: uuid.UUID
    args: dict[str, Any] | None
    diff_url: str | None
    decided_by: uuid.UUID | None
    decided_at: datetime | None
    reason: str | None
    redacted: bool
    external: ApprovalExternalOut | None
    expires_at: datetime
    created_at: datetime
    version: int
    personal: bool = False
    reads: bool = False
    mail: ApprovalMailOut | None = None

    @classmethod
    def of(cls, shown: Shown[Approval]) -> "ApprovalOut":
        a = shown.row
        diff = f"/api/approvals/{a.id}/diff" if shown.addressed and a.tool in PAGE_TOOLS else None
        return cls(
            id=a.id,
            run_id=a.run_id,
            conversation_id=shown.run.conversation_id,
            message_id=a.message_id,
            step=a.step,
            call_id=a.call_id,
            tool=a.tool,
            summary=a.summary if shown.addressed else None,
            state=a.state,
            outcome=a.outcome,
            addressed_to=a.addressed_to,
            args=a.args if shown.addressed else None,
            diff_url=diff,
            decided_by=a.decided_by,
            decided_at=a.decided_at,
            reason=a.reason if shown.addressed else None,
            redacted=not shown.addressed,
            external=_external(a.subjects),
            expires_at=a.expires_at,
            created_at=a.created_at,
            version=a.version,
            personal=a.personal,
            reads=_reads(a.tool),
            mail=ApprovalMailOut.of(shown.mail) if shown.mail is not None else None,
        )


# READ in the catalog, but released they write a message: the question card, the answer.
_SPEAKS = frozenset({"ask_user", "submit_result"})


def _reads(tool: str) -> bool:
    """A catalog tool that writes nothing at all (an external tool sends what it is
    given; `ask_user` and `submit_result` write a message once released)."""
    spec = CATALOG.get(tool)
    return spec is not None and spec.effect == Effect.READ and tool not in _SPEAKS


def _external(subjects: list[dict[str, Any]]) -> ApprovalExternalOut | None:
    ids = {s.get("kind"): s.get("id") for s in subjects}
    if "mcp_server" not in ids or "mcp_tool" not in ids:
        return None
    return ApprovalExternalOut(server_id=ids["mcp_server"], tool_id=ids["mcp_tool"])


class ApprovalDecide(BaseModel):
    """`approve` or `reject`; `reason` goes to the model (as untrusted text) on a
    rejection; `version`: the approval's, as read."""

    model_config = ConfigDict(extra="forbid")

    decision: Literal["approve", "reject"]
    reason: (
        Annotated[str, StringConstraints(strip_whitespace=True, max_length=MAX_REASON_CHARS)] | None
    ) = None
    version: int


class QuestionOut(BaseModel):
    """An agent's question; `question` and `answer` only for the person asked (for
    everyone else null, with `redacted` true: the model's words, as in the run view)."""

    id: uuid.UUID
    run_id: uuid.UUID
    conversation_id: uuid.UUID
    message_id: uuid.UUID | None
    question: str | None
    redacted: bool
    state: QuestionState
    addressed_to: uuid.UUID
    answer: str | None
    answered_at: datetime | None
    expires_at: datetime
    created_at: datetime
    version: int

    @classmethod
    def of(cls, shown: Shown[RunQuestion]) -> "QuestionOut":
        q = shown.row
        return cls(
            id=q.id,
            run_id=q.run_id,
            conversation_id=shown.run.conversation_id,
            message_id=q.message_id,
            question=q.question if shown.addressed else None,
            redacted=not shown.addressed,
            state=q.state,
            addressed_to=q.addressed_to,
            answer=q.answer if shown.addressed else None,
            answered_at=q.answered_at,
            expires_at=q.expires_at,
            created_at=q.created_at,
            version=q.version,
        )


class QuestionAnswer(BaseModel):
    model_config = ConfigDict(extra="forbid")

    text: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=MAX_ANSWER_CHARS)
    ]
    version: int
