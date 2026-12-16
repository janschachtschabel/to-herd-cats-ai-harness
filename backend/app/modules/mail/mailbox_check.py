"""„Prüfen“ of a mailbox (plan M11 decision 3, task 11; split from
`mailbox_changes.py`, behaviour unchanged).

`check` ("Prüfen", `mail.moderate` for a space's): asks the servers with the stored
access. Success resumes a mailbox paused by failures or refused before; a refusal
of the credentials turns it `needs_reconnect`; any other failure is only noted
(`last_code`). `version` rises only when the state changes. Like connecting, it
needs `mail.connect` (the switch on, the person held FOR SHARE before the row, at
the start and again before the write; review R11-2): while mail is off nothing is
asked or resumed (403). A mailbox the switch or a deactivation paused is not asked
(409 `mailbox.paused`), nor one without its access (409 `mailbox.needs_reconnect`).
A route changed meanwhile writes nothing.

`settle` is what a check's outcome leaves (also a new route's, `mailbox_changes.py`,
and a fresh Gmail consent's, `gmail_consent.py`, review M11b MB-2); it never clears
`mail.intake_limited`, which only the poll clears (R15b-8, review M11b MB-4:
`forget_code`). `reach_moderated` the 404 for a mailbox she may not moderate, before
anything is held."""

import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.access import Action, Actor
from app.core.errors import Conflict
from app.modules.mail import access, checking, intake_switch, notifications
from app.modules.mail import live as mail_live
from app.modules.mail.mailbox_rules import Between, hold_switch, lock_reached, reach_locked
from app.modules.mail.models import INTAKE_LIMITED, Mailbox, MailboxState, PauseCode
from app.modules.mail.provider import MailFailed, NotAuthorized
from app.modules.mail.providers import provider_for
from app.modules.mail.repository import MailboxRepository

RESTING = frozenset({PauseCode.SWITCH_OFF, PauseCode.USER_DEACTIVATED})


async def reach_moderated(session: AsyncSession, actor: Actor, mailbox_id: uuid.UUID) -> None:
    """404 for a mailbox she may not moderate, before anything is held."""
    repo = MailboxRepository(session, actor.org_id)
    await access.reached(session, actor, await repo.get(mailbox_id), Action.MAIL_MODERATE)


def forget_code(box: Mailbox) -> None:
    """The last failure's code forgotten, never the intake's cap (only its poll)."""
    if box.last_code != INTAKE_LIMITED:
        box.last_code = None


def settle(box: Mailbox, failed: MailFailed | None) -> bool:
    """The state a check's outcome leaves; True when it changed (version + 1)."""
    if box.pause_code in RESTING:
        return False
    before = (box.state, box.pause_code)
    if failed is None:
        box.state, box.pause_code = MailboxState.ACTIVE.value, None
        forget_code(box)
        intake_switch.checked(box)  # the intake's failures forgotten, due again
    elif isinstance(failed, NotAuthorized):
        box.state, box.pause_code = MailboxState.NEEDS_RECONNECT.value, None
        box.last_code = failed.code
    else:
        box.last_code = failed.code
    return (box.state, box.pause_code) != before


class MailboxCheck:
    def __init__(self, session: AsyncSession, *, between: Between | None = None) -> None:
        self.session = session
        self.between: Between = between or session.commit

    async def check(self, actor: Actor, mailbox_id: uuid.UUID) -> Mailbox:
        await reach_moderated(self.session, actor, mailbox_id)
        await hold_switch(self.session, actor)  # mail off: nothing is asked (R11-2)
        box = await lock_reached(self.session, actor, mailbox_id)
        if box.pause_code in RESTING:
            raise Conflict(code="mailbox.paused", details={"pause_code": box.pause_code})
        provider = provider_for(box.kind)
        connector = await access.connector_of(self.session, box)
        if connector is None:
            raise Conflict(code="mailbox.needs_reconnect")
        given = await access.of_mailbox(self.session, box, connector)
        seen = (box.route_version, box.connector_id)
        await checking.count(self.session, actor)
        await self.between()
        failed = await checking.ask(provider, given, box.id, actor)
        await hold_switch(self.session, actor)  # switched off meanwhile: nothing written
        box = await reach_locked(self.session, actor, mailbox_id, Action.MAIL_MODERATE)
        if box.pause_code in RESTING or (box.route_version, box.connector_id) != seen:
            return box  # another route meanwhile: this answer is not its
        usable = box.state in access.USABLE
        if settle(box, failed):
            box.version += 1
            intake_switch.changed(box)
        await self.session.flush()
        if usable and isinstance(failed, NotAuthorized):  # refused now: told (task 15a)
            await notifications.paused(self.session, box, failed.code)
        await mail_live.changed(self.session, box, actor)
        return box
