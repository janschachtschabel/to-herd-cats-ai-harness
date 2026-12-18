"""The end of a Gmail consent (plan M11 decision 3, task 11), called by
`oauth/purpose_hooks.py` from the OAuth flow's end (`oauth/flow.py`), as Drive's
(`drive/consent.py`):

1. `identify` (after the code exchange, no transaction open, I5): the address the fresh
   token reaches (`gmail_profile.address_of`); a failure is the flow's `failed`, nothing
   stored.
2. `admit` (the mailbox locked before its connector, M11's lock order): a mailbox
   whose address is set keeps it, so another account is `OtherAccount` (the flow
   answers `other_account` and drops the new tokens; the address never changes, a
   send's release binds it).
3. `connected` (after the tokens are stored on the connector): the mailbox learns its
   address at the first consent, turns `active` unless the switch or the person's
   standing paused it (a pause by failures ends, its failures forgotten and the intake
   due again, as after "Prüfen": `mailbox_check.settle`, review M11b MB-2), forgets
   the last code (never the intake's cap, R15b-8), and is audited `mail.connected`
   (ids, kind, ownership, never the address).
"""

import uuid
from dataclasses import dataclass

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.access import Actor
from app.core.google_api import GoogleError
from app.modules.audit.recorder import record
from app.modules.mail import gmail_profile
from app.modules.mail import live as mail_live
from app.modules.mail.mailbox_check import RESTING, forget_code, settle
from app.modules.mail.models import Mailbox
from app.modules.mail.repository import MailboxRepository
from app.modules.oauth.protocol import Tokens

CONNECTED = "mail.connected"


class ConsentFailed(Exception):
    """The address could not be told (a Google error or an answer off the form)."""


class OtherAccount(Exception):
    """The consent reached another address than the mailbox's."""


@dataclass(frozen=True, slots=True)
class Admitted:
    mailbox: Mailbox
    address: str
    first: bool  # the first consent of this mailbox


async def identify(connector_id: uuid.UUID, tokens: Tokens) -> str:
    access = gmail_profile.fixed_access(connector_id, tokens.access_token)
    try:
        return await gmail_profile.address_of(access)
    except GoogleError:
        raise ConsentFailed() from None


async def admit(
    session: AsyncSession, org_id: uuid.UUID, connector_id: uuid.UUID, address: str
) -> Admitted | None:
    """None: no mailbox holds the connector (it was disconnected meanwhile)."""
    box = await MailboxRepository(session, org_id).by_connector(connector_id, lock=True)
    if box is None:
        return None
    if box.address is not None and box.address.lower() != address.lower():
        raise OtherAccount()
    return Admitted(box, address, box.address is None)


async def connected(session: AsyncSession, actor: Actor, admitted: Admitted) -> None:
    box = admitted.mailbox
    if box.address is None:
        box.address = admitted.address
    if box.pause_code in RESTING:
        forget_code(box)  # the switch or her standing decides when it resumes
    else:
        settle(box, None)
    box.version += 1
    await session.flush()
    details: dict[str, object] = {
        "kind": box.kind,
        "ownership": box.ownership.value,
        "first": admitted.first,
    }
    if box.space_id is not None:
        details["space_id"] = str(box.space_id)
    await record(session, actor, CONNECTED, "mailbox", box.id, details)
    await mail_live.changed(session, box, actor)
