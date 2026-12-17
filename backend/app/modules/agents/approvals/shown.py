"""What a personal release shows (module review M8 3, H5): under the personal mark the
person releases exactly what she is shown, in full. A call's arguments are shown
whole; a page's new content as its diff against the page now, which stops at
`HERD_DIFF_MAX_LINES` (`proposals/rules.fits`). A change beyond that cannot be shown
in full, so it cannot be released: the gate refuses the call before any card
(`NOT_SHOWN`, the model reads it and the run view shows it to her), and an approval
asked before the limit was lowered cannot be approved (409
`approval.not_shown_in_full`).

`send_mail` (plan M11 task 19): the person asked reads the mail it would send (`mail_of`:
the draft in exactly the version the release is bound to, `mail/approval_view.py`),
while it waits and while she may still send from that mailbox; a draft or mailbox
changed since shows as stale. She releases it only while she may send from it
(`may_release`: a team mailbox's `mail.send` is the tool's action, her own mailbox
only its owner while she holds `mail.connect`)."""

import uuid
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.access import Actor
from app.core.errors import NotFound
from app.modules.agents.approvals.models import Approval, ApprovalState
from app.modules.mail import approval_view
from app.modules.proposals import rules
from app.modules.wiki.visibility import PageReader

PAGE_TOOLS = frozenset({"update_page", "propose_page_change"})  # a diff to show
SEND_MAIL = "send_mail"
NOT_SHOWN_CODE = "personal_release.too_large"
NOT_SHOWN = (
    f"Refused ({NOT_SHOWN_CODE}): you have read something through the asking person's "
    "own connection in this run, so she must see exactly what you would write before "
    "she releases it, and this change is too large to show her in full. Nothing was "
    "written and she was not asked. Write a smaller change, or tell her here."
)


async def shown_in_full(
    session: AsyncSession, actor: Actor, tool: str, args: dict[str, Any], *, for_ai: bool
) -> bool:
    """Whether a release card can show the call's content in full (a page it cannot
    find: yes, the call finds nothing either). `for_ai`: read as the run's actor."""
    if tool not in PAGE_TOOLS:
        return True
    reader = PageReader(session)
    page_id = uuid.UUID(str(args["page_id"]))
    try:
        page = await (reader.for_ai(actor, page_id) if for_ai else reader.readable(actor, page_id))
    except NotFound:
        return True
    return rules.fits(page.content_md, str(args["content_md"]))


def _bound(approval: Approval) -> dict[str, tuple[uuid.UUID, int]]:
    """The objects the release is bound to, by kind: id and version."""
    return {str(s["kind"]): (uuid.UUID(str(s["id"])), int(s["version"])) for s in approval.subjects}


async def mail_of(
    session: AsyncSession, actor: Actor, approval: Approval
) -> approval_view.Shown | approval_view.Stale | None:
    """The mail a waiting `send_mail` release would send, for the person asked."""
    if approval.tool != SEND_MAIL or approval.state != ApprovalState.PENDING:
        return None
    bound = _bound(approval)
    if "mail_draft" not in bound or "mailbox" not in bound:
        return approval_view.Stale()
    (draft_id, version), (mailbox_id, route_version) = bound["mail_draft"], bound["mailbox"]
    if not await approval_view.may_send(session, actor, mailbox_id):
        return approval_view.Stale()
    shown = await approval_view.for_draft(session, actor.org_id, draft_id, version, route_version)
    if isinstance(shown, approval_view.Shown) and shown.mailbox_id != mailbox_id:
        return approval_view.Stale()
    return shown


async def may_release(session: AsyncSession, actor: Actor, approval: Approval) -> bool:
    """Whether `actor` may release the call beyond the tool's action: a mail only from
    a mailbox she may send from now."""
    if approval.tool != SEND_MAIL:
        return True
    mailbox = _bound(approval).get("mailbox")
    return mailbox is not None and await approval_view.may_send(session, actor, mailbox[0])
