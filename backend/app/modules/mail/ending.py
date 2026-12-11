"""Mailboxes that end or rest without their owner disconnecting them (plan M11
decisions 3 and 5, task 11), in the caller's transaction, audited with ids, counts, hosts
and a reason, never an address:

- `release(session, actor, boxes, reason)`: the one way a mailbox goes (also
  "Trennen"): a Gmail one's tokens revoked at Google after the commit
  (`oauth/revocation.py`), then the row and its connector deleted. The rows come
  locked; their connectors are locked after them (M11's lock order). Drafts go with
  the row (task 13: `mail_draft` cascades); refs keep what they hold (task 14).
- `end_person` / `end_space`: a person or space about to be deleted: hers or its
  mailboxes are revoked first, as the cascade alone revokes nothing. No path deletes a
  space today; rejecting a never-active signup (`users/service.reject_signup`) ends the
  person's.
- `pause(..., code)` / `resume_switch` / `resume_person`: the switch off pauses every
  mailbox not paused (`switch_off`) and takes over a pause by failures of a space's or
  an active person's mailbox (review R11-2: off, mail rests whatever its reason; on
  again, such a mailbox resumes like the others and the intake judges it anew); a
  person's deactivation pauses hers (`user_deactivated`, also over the switch's
  pause); the switch on again resumes only
  what it paused (a mailbox of an inactive person stays), her reactivation hers
  (paused by the switch instead while it is off). The switch is held FOR SHARE first
  on a person's paths (review M11 R3-1; the switch's own paths hold it FOR UPDATE), and
  the rows are locked in id order before they are written (R3-4). `mail.paused` /
  `mail.resumed`. A resumed mailbox that waits for a new password or consent tells its
  people then (`notifications.resumed`, `mail_paused`, R3-3, task 15a).
- `access_lost(boxes)`: the connector of each went with a moved mail app
  (`connectors/moving.py`, the rows locked before their connectors; the foreign key
  sets `connector_id` NULL): those that were usable turn `needs_reconnect` with
  `ACCESS_LOST` and a new `version`, so a read or send begun before writes nothing
  (telling them is task 15a's)."""

import uuid
from collections.abc import Sequence

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.actor import Actor
from app.modules.audit.recorder import record
from app.modules.connectors.models import Connector, Purpose
from app.modules.connectors.repository import delete_connectors
from app.modules.integrations.repository import IntegrationSettingRepository
from app.modules.mail import access, notifications
from app.modules.mail import live as mail_live
from app.modules.mail.models import Mailbox, MailboxState, PauseCode
from app.modules.mail.repository import MailboxRepository
from app.modules.oauth.repository import ClientRepository
from app.modules.oauth.revocation import schedule_revocation

DISCONNECTED = "mail.disconnected"
PAUSED = "mail.paused"
RESUMED = "mail.resumed"
ACCESS_LOST = "mail.access_lost"
_USABLE = (MailboxState.ACTIVE, MailboxState.FAILING)


async def release(
    session: AsyncSession, actor: Actor, boxes: Sequence[Mailbox], reason: str
) -> None:
    """See the module's docstring; `reason` goes into each audit entry."""
    clients = ClientRepository(session, actor.org_id, Purpose.MAIL)
    rows = MailboxRepository(session, actor.org_id)
    connectors: list[Connector] = []
    for box in boxes:
        connector = await access.connector_of(session, box, lock=True)
        if connector is not None:
            if connector.oauth_client_id is not None:
                client = await clients.get(connector.oauth_client_id)
                if client is not None:
                    schedule_revocation(session, connector, client)
            connectors.append(connector)
        details: dict[str, object] = {"reason": reason, "ownership": box.ownership.value}
        if box.space_id is not None:
            details["space_id"] = str(box.space_id)
        if box.imap_host is not None:
            details["imap_host"] = box.imap_host
        await record(session, actor, DISCONNECTED, "mailbox", box.id, details)
        await mail_live.changed(session, box, actor)
        await rows.delete(box)
    await delete_connectors(session, connectors)


async def end_person(session: AsyncSession, actor: Actor, user_id: uuid.UUID) -> None:
    boxes = await MailboxRepository(session, actor.org_id).of_owner(user_id)
    await release(session, actor, boxes, "user_deleted")


async def end_space(session: AsyncSession, actor: Actor, space_id: uuid.UUID) -> None:
    boxes = await MailboxRepository(session, actor.org_id).of_spaces([space_id])
    await release(session, actor, boxes, "space_deleted")


async def _switch_on(session: AsyncSession, actor: Actor) -> bool:
    """The switch held FOR SHARE before the person's rows are locked; the row made at
    version 1 if missing, so it is always there to hold (as Drive's, review R3-1, R11-6).
    The person's row is the caller's (`UserService` wrote it)."""
    return (await IntegrationSettingRepository(session, actor.org_id).held()).mail_enabled


async def pause(
    session: AsyncSession, actor: Actor, code: PauseCode, *, owner_id: uuid.UUID | None = None
) -> None:
    if owner_id is not None:
        await _switch_on(session, actor)
    paused = await MailboxRepository(session, actor.org_id).pause(code, owner_id=owner_id)
    await mail_live.changed_ids(session, actor.org_id, paused, actor)
    await _audit(session, actor, PAUSED, code, paused, owner_id)


async def resume_switch(session: AsyncSession, actor: Actor) -> None:
    repo = MailboxRepository(session, actor.org_id)
    resumed = await repo.resume(PauseCode.SWITCH_OFF, still=None)
    await mail_live.changed_ids(session, actor.org_id, resumed, actor)
    await _audit(session, actor, RESUMED, PauseCode.SWITCH_OFF, resumed, None)
    await notifications.resumed(session, actor.org_id, resumed)


async def resume_person(session: AsyncSession, actor: Actor, user_id: uuid.UUID) -> None:
    switch_on = await _switch_on(session, actor)
    repo = MailboxRepository(session, actor.org_id)
    still = None if switch_on else PauseCode.SWITCH_OFF
    moved = await repo.resume(PauseCode.USER_DEACTIVATED, owner_id=user_id, still=still)
    await mail_live.changed_ids(session, actor.org_id, moved, actor)
    if switch_on:
        await _audit(session, actor, RESUMED, PauseCode.USER_DEACTIVATED, moved, user_id)
        await notifications.resumed(session, actor.org_id, moved)


async def _audit(
    session: AsyncSession,
    actor: Actor,
    action: str,
    code: PauseCode,
    ids: list[uuid.UUID],
    owner_id: uuid.UUID | None,
) -> None:
    if not ids:
        return
    details = {"reason": code.value, "count": len(ids), "ids": sorted(str(i) for i in ids)}
    if owner_id is not None:
        await record(session, actor, action, "user", owner_id, details)
    else:
        await record(session, actor, action, "organization", actor.org_id, details)


async def access_lost(session: AsyncSession, boxes: Sequence[Mailbox]) -> None:
    """See the module's docstring."""
    for box in boxes:
        if box.state in _USABLE:
            box.state = MailboxState.NEEDS_RECONNECT.value
            box.version += 1
            await notifications.paused(session, box, ACCESS_LOST)
            await mail_live.changed(session, box)
    await session.flush()
