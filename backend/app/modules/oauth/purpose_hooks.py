"""What the end of an OAuth flow does per purpose (`flow.FlowService.finish`), so the
flow itself stays the same for every purpose:

- `calendar` (plan M10 task 13c): a calendar access connected resumes its accounts that
  waited for it (`sync/standing.access_restored`).
- `drive` (plan M11 decision 3, task 3): after the code exchange, with no transaction
  open, the fresh token says which Google account it reaches (`drive/consent.py`); the
  Drive connection is locked before its connector and must be the same account it was
  (`Refused(OTHER_ACCOUNT)`: nothing is stored). A refused consent (`FAILED`,
  `OTHER_ACCOUNT`, `INVALID`) only forgets the new tokens and never revokes them: Google
  revokes the whole grant of an account and app, so a revocation would also kill the
  tokens a working connection on that account keeps (review M11 R3-2); an unused
  refresh token stays at Google until the person removes the app. Once the tokens are
  stored, the connection turns active.
- `mail` (plan M11 task 11): a Gmail mailbox learns its address at the consent
  (`mail/gmail_consent.py`, `users.getProfile`), with the same rules as Drive: the
  mailbox is locked before its connector, another address is `OTHER_ACCOUNT`, and a
  refused consent never revokes.
- `backup` (plan backup nach Google Drive): the copies begin at once
  (`backup_drive/consent.connected`); any Google account will do, another one than
  before too.

The modules are imported where they are used: they build on `oauth`."""

import uuid
from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.access import Actor
from app.modules.connectors.models import Connector, Purpose
from app.modules.oauth.protocol import Tokens


class Refusal(StrEnum):
    FAILED = "failed"
    OTHER_ACCOUNT = "other_account"
    INVALID = "invalid"


class Refused(Exception):
    def __init__(self, refusal: Refusal) -> None:
        super().__init__(refusal.value)
        self.refusal = refusal


@dataclass(frozen=True, slots=True)
class Consent:
    """What a purpose learned between the exchange and storing the tokens."""

    purpose: Purpose
    held: object = None  # the drive or mail module's `Admitted`


async def before_store(
    session: AsyncSession,
    purpose: Purpose,
    org_id: uuid.UUID,
    connector_id: uuid.UUID,
    tokens: Tokens,
) -> Consent:
    """Called right after the exchange, before anything is read in a new transaction:
    the network first, then the purpose's rows locked before the connector."""
    if purpose == Purpose.MAIL:
        return await _mail_before(session, org_id, connector_id, tokens)
    if purpose != Purpose.DRIVE:
        return Consent(purpose)
    from app.modules.drive import consent, identity  # noqa: PLC0415 -- drive uses oauth

    try:
        subject = await consent.identify(connector_id, tokens)
        admitted = await consent.admit(session, org_id, connector_id, subject)
    except consent.ConsentFailed:
        raise Refused(Refusal.FAILED) from None
    except identity.OtherAccount:
        raise Refused(Refusal.OTHER_ACCOUNT) from None
    if admitted is None:
        raise Refused(Refusal.INVALID)
    return Consent(purpose, admitted)


async def after_store(
    session: AsyncSession, actor: Actor, consent: Consent, connector: Connector, now: datetime
) -> None:
    if consent.purpose == Purpose.CALENDAR:
        from app.modules.calendars.sync.standing import access_restored  # noqa: PLC0415

        await access_restored(session, actor.org_id, connector.id, now)
    elif consent.purpose == Purpose.DRIVE:
        from app.modules.drive import consent as drive_consent  # noqa: PLC0415

        assert isinstance(consent.held, drive_consent.Admitted)
        await drive_consent.connected(session, actor, consent.held)
    elif consent.purpose == Purpose.MAIL:
        from app.modules.mail import gmail_consent  # noqa: PLC0415

        assert isinstance(consent.held, gmail_consent.Admitted)
        await gmail_consent.connected(session, actor, consent.held)
    elif consent.purpose == Purpose.BACKUP:
        from app.modules.backup_drive import consent as backup_consent  # noqa: PLC0415

        await backup_consent.connected(session, actor.org_id, connector.id, now)


async def _mail_before(
    session: AsyncSession, org_id: uuid.UUID, connector_id: uuid.UUID, tokens: Tokens
) -> Consent:
    from app.modules.mail import gmail_consent  # noqa: PLC0415 -- mail uses oauth

    try:
        address = await gmail_consent.identify(connector_id, tokens)
        admitted = await gmail_consent.admit(session, org_id, connector_id, address)
    except gmail_consent.ConsentFailed:
        raise Refused(Refusal.FAILED) from None
    except gmail_consent.OtherAccount:
        raise Refused(Refusal.OTHER_ACCOUNT) from None
    if admitted is None:
        raise Refused(Refusal.INVALID)
    return Consent(Purpose.MAIL, admitted)
