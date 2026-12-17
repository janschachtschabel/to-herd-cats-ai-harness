"""The third step of sending a draft (`sending.py`, plan M11 decision 15, I7, task 13):
`finish`, in one transaction once the provider answered. The provider's answer is
written for the mailbox first (`backoff.after_call`; a refused sign-in turns it
`needs_reconnect`; the wire's own `mail.busy` says nothing of the mailbox), then the
draft, only while it is still `sending` at the version `begin` left and not stale
(`draft_models.stale`: a call that outlived `SEND_STALE` writes nothing, its draft
already counts as `unknown`): `sent` (`ended_at`, audited `mail.sent` with ids and
the count of recipients; a run's send as the system with the run's and the agent's
ids, review M11 R19M-8), `failed` with the code, or `unknown` with the code.
`announce` tells who reads the draft that its state changed (also `begin`'s)."""

import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.access import Actor
from app.core.authorship import Authorship, acting
from app.core.outbox import EventActor
from app.core.principal import Principal
from app.modules.audit.recorder import record, record_system
from app.modules.mail import backoff, draft_reach
from app.modules.mail import live as mail_live
from app.modules.mail.access import MailboxRef
from app.modules.mail.draft_models import DraftState, MailDraft, stale
from app.modules.mail.draft_repository import DraftRepository
from app.modules.mail.provider import (
    AUTH_FAILED,
    BUSY,
    RECIPIENT_REFUSED,
    SEND_REFUSED,
    MailFailed,
    NotAuthorized,
)
from app.modules.mail.transmitting import Outcome, Refused, Sendable, Sent

# Refusals about the mail, not the mailbox: the server answered.
_ANSWERED = frozenset({RECIPIENT_REFUSED, SEND_REFUSED, BUSY})


def _for_mailbox(outcome: Outcome) -> MailFailed | None:
    if isinstance(outcome, Sent) or outcome.code in _ANSWERED:
        return None
    if outcome.code == AUTH_FAILED:
        return NotAuthorized()
    return MailFailed(outcome.code)


async def finish(
    session: AsyncSession,
    org_id: uuid.UUID,
    sendable: Sendable,
    outcome: Outcome,
    *,
    by: Actor | None,
    run: Authorship | None = None,
) -> MailDraft | None:
    """The outcome written (see the module); the draft as it then stands. `run`: the
    agent's run that sends (task 19), named in the audit by its ids (R19M-8)."""
    if not (isinstance(outcome, Refused) and outcome.code == BUSY):
        await backoff.after_call(
            session,
            sendable.ref.id,
            _for_mailbox(outcome),
            draft_reach.CLOCK.now(),
            route_version=sendable.ref.route_version,
            began=sendable.began,
        )
    draft = await DraftRepository(session, org_id).get(sendable.draft_id, lock=True)
    now = draft_reach.CLOCK.now()
    if (
        draft is None
        or draft.state != DraftState.SENDING
        or draft.version != sendable.version
        or stale(draft, now)
    ):
        return draft  # resent, discarded or gone meanwhile, or stale: nothing is written
    if isinstance(outcome, Sent):
        draft.state = DraftState.SENT.value
        draft.ended_at = now
        draft.last_code = outcome.copy_code
        details = {"mailbox_id": str(draft.mailbox_id), "recipients": len(sendable.recipients)}
        if by is not None:
            await record(session, by, "mail.sent", "mail_draft", draft.id, details)
        else:
            if run is not None and run.run_id is not None:
                details |= {"run_id": str(run.run_id), "agent_id": str(run.principal.id)}
            await record_system(session, org_id, "mail.sent", "mail_draft", draft.id, details)
    elif isinstance(outcome, Refused):
        draft.state = DraftState.FAILED.value
        draft.last_code = outcome.code
    else:
        draft.state = DraftState.UNKNOWN.value  # it may have gone
        draft.last_code = outcome.code
    draft.version += 1
    await session.flush()
    await announce(session, org_id, sendable.ref, by, run)
    return draft


async def announce(
    session: AsyncSession,
    org_id: uuid.UUID,
    ref: MailboxRef,
    by: Actor | None,
    run: Authorship | None,
) -> None:
    """A draft's state changed: to the space's readers, or to the person of her own
    mailbox when an agent's run sent it (R19M-6)."""
    if by is not None:
        await mail_live.draft_changed(session, org_id, ref.id, ref.space_id, by)
        return
    who = acting(EventActor(org_id, Principal.system()), run)
    owner = ref.owner_id if run is not None else None
    await mail_live.draft_changed(session, org_id, ref.id, ref.space_id, who, owner_id=owner)
