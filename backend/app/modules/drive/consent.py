"""The end of a Drive consent (plan M11 decision 3), called by `oauth/purpose_hooks.py`
from the OAuth flow's end (`oauth/flow.py`):

1. `identify` (after the code exchange, no transaction open, I5): which Google account
   the fresh token reaches (`identity.subject_of`); a failure is the flow's `failed`,
   nothing stored.
2. `admit` (the connection locked before its connector, M11's lock order): the hash to
   keep (`identity.judged`); another account than the one kept is `OtherAccount`, so
   "Neu verbinden" changes nothing (the flow answers `other_account` and forgets the new
   tokens).
3. `connected` (after the tokens are stored on the connector): the connection keeps
   the hash (a hash learned anew under an unknown key also audited `RELEARNED`, ids
   only), turns `active` unless paused (a pause stays: the switch or the person's
   standing decides), forgets the last refusal, and is audited `drive.connected`. A
   space's connection takes the space's links whose connection went and which came
   through a space connection (`links.adopt_orphans`, decision 3; never a personal
   one's).
"""

import uuid
from dataclasses import dataclass

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.access import Actor
from app.core.google_api import GoogleError
from app.modules.audit.recorder import record
from app.modules.drive import identity
from app.modules.drive.links import adopt_orphans
from app.modules.drive.models import AccountState, DriveAccount
from app.modules.drive.repository import DriveAccountRepository
from app.modules.oauth.protocol import Tokens

CONNECTED = "drive.connected"
RELEARNED = "drive.account_identity_relearned"


class ConsentFailed(Exception):
    """The account could not be told (a Google error, or no key)."""


@dataclass(frozen=True, slots=True)
class Admitted:
    account: DriveAccount
    sub_hash: str
    first: bool  # the first consent of this connection
    relearned: bool  # the kept hash was under a key that is gone (R3-6)


async def identify(connector_id: uuid.UUID, tokens: Tokens) -> str:
    access = identity.fixed_access(connector_id, tokens.access_token)
    try:
        return await identity.subject_of(access)
    except GoogleError:
        raise ConsentFailed() from None


async def admit(
    session: AsyncSession, org_id: uuid.UUID, connector_id: uuid.UUID, subject: str
) -> Admitted | None:
    """None: no connection holds the connector (it was disconnected meanwhile)."""
    account = await DriveAccountRepository(session, org_id).by_connector(connector_id, lock=True)
    if account is None:
        return None
    try:
        kept = identity.judged(account.google_sub_hash, subject)
    except identity.KeyMissing:
        raise ConsentFailed() from None
    return Admitted(account, kept.sub_hash, account.google_sub_hash is None, kept.relearned)


async def connected(session: AsyncSession, actor: Actor, admitted: Admitted) -> None:
    account = admitted.account
    account.google_sub_hash = admitted.sub_hash
    if account.state != AccountState.PAUSED:
        account.state = AccountState.ACTIVE
    account.last_code = None
    account.version += 1
    await session.flush()
    await adopt_orphans(session, account)
    details: dict[str, object] = {
        "ownership": account.ownership.value,
        "first": admitted.first,
    }
    if account.space_id is not None:
        details["space_id"] = str(account.space_id)
    await record(session, actor, CONNECTED, "drive_account", account.id, details)
    if admitted.relearned:  # the same-account rule could not be judged this once
        relearned = {k: v for k, v in details.items() if k != "first"}
        await record(session, actor, RELEARNED, "drive_account", account.id, relearned)
