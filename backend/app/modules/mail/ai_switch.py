"""A person lets her agents read her own mailbox (plan M11 decision 19, task 18), in
`PATCH /api/mailboxes/{id}` (`mailbox_changes.update`; a personal mailbox is reached by
its owner alone, an admin too gets 404).

Only a personal mailbox (a space's: 422 `mailbox.ai_access_personal_only`; agents never
read a team mailbox, J6), default off. On, a run that works for her alone (her DM with
the agent, her own automation) may search and read it (`mail/agent_access.py`)."""

from app.core.errors import ValidationFailed
from app.modules.mail.models import Mailbox

PERSONAL_ONLY = "mailbox.ai_access_personal_only"


def switch_ai(box: Mailbox, on: bool) -> bool:
    """Whether the switch changed."""
    if on == box.ai_access:
        return False
    if on and box.space_id is not None:
        raise ValidationFailed(code=PERSONAL_ONLY)
    box.ai_access = on
    return True
