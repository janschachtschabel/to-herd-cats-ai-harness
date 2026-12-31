"""What agents may do with a mailbox, in `PATCH /api/mailboxes/{id}`
(`mailbox_changes.update`: a personal mailbox is reached by its owner alone, an admin too
gets 404; a space's by its moderators).

- `ai_access` (plan M11 decision 19, task 18): only a personal mailbox (a space's: 422
  `mailbox.ai_access_personal_only`; agents never read a team mailbox, J6), default off.
  On, a run that works for her alone (her DM with the agent, her own automation) may
  search and read it (`mail/agent_access.py`).
- `agents_send` (Jan, 30 Dec 2026), default off: an agent that works on its own
  (`agent.autonomous`) sends from the mailbox without a release of each mail
  (`agents/outside_sending.on_its_own`). A personal one only while agents may read it
  (422 `mailbox.agents_send_needs_access`): closing it to them ends this too. The
  interface warns before it is switched on."""

from app.core.errors import ValidationFailed
from app.modules.mail.models import Mailbox

PERSONAL_ONLY = "mailbox.ai_access_personal_only"
NEEDS_ACCESS = "mailbox.agents_send_needs_access"


def open_to_agents(box: Mailbox) -> bool:
    """Whether an agent may send from it unasked: a personal one only while agents may
    read it."""
    return box.agents_send and (box.space_id is not None or box.ai_access)


def switch(box: Mailbox, ai_access: bool | None, agents_send: bool | None) -> list[str]:
    """The names of the switches that changed (None: left as it is)."""
    before = (box.ai_access, box.agents_send)
    if ai_access is not None and ai_access != box.ai_access:
        if ai_access and box.space_id is not None:
            raise ValidationFailed(code=PERSONAL_ONLY)
        box.ai_access = ai_access
    reachable = box.space_id is not None or box.ai_access
    if agents_send and not reachable:
        raise ValidationFailed(code=NEEDS_ACCESS)
    box.agents_send = reachable and (box.agents_send if agents_send is None else agents_send)
    after = (box.ai_access, box.agents_send)
    names = ("ai_access", "agents_send")
    return [n for n, old, new in zip(names, before, after, strict=True) if old != new]
