"""The one place that hands out a mailbox's access (plan M11 decision 3, task 11).

- `for_use(session, actor, mailbox_id, action)`: a personal mailbox's to its person
  alone and only while she holds `mail.connect` (as Drive's `details.candidates`: a guest's
  or, with mail off, anyone's own mailbox is not there for her, review R11-5; anyone
  else, an admin too: 404 `mailbox.not_found`, as for an unknown id); a
  team mailbox's to whoever holds `action` (`mail.read`, `mail.send`, `mail.moderate`)
  in its space now, through `access.require` (an admin without a membership: audited);
  anyone else 404. A mailbox that rests (`paused`, `needs_reconnect`) gives none: 409
  `mailbox.unavailable` with `details.state`; a kind this process serves no provider
  for: 409 `mailbox.provider_unavailable`.
- `MailboxRef` is plain values (id, kind, address, space, personal, the route's
  version the access was read for): what a caller carries past its transaction,
  never the row.
- `may_read(session, actor, box)`: whether `for_use` with `mail.read` would reach it by
  its rights now, without an audit (a ticket's refs, task 14).
- `of_mailbox(session, box, connector)`: the access of a mailbox a service has already
  reached and checks at its servers (`mailbox_changes.py`), and `for_use`'s.

The password leaves the connector only here (`credentials.password_for`, `password_of`),
into `Access.secret` (never in a repr); a stored password the key cannot read is 409
`mailbox.needs_reconnect`. A Gmail mailbox's access is its OAuth connector's
(`core/google_api.access_for` with purpose `mail`, to `gmail/reaching.ORIGINS` only,
Task 10), read in the caller's transaction without asking Google; a token the key
cannot read or a connector that is no OAuth one is 409 `mailbox.needs_reconnect`.
`Access.address` is the mailbox's address, the one sender (decision 15)."""

import uuid
from dataclasses import dataclass, replace

from pydantic import SecretStr
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.access import Action, Actor, can, require
from app.core.errors import Conflict, NotFound
from app.core.google_api import GoogleError, access_for
from app.core.principal import PrincipalType
from app.modules.connectors.credentials import CredentialUnavailable, password_for
from app.modules.connectors.models import Connector, Purpose
from app.modules.connectors.repository import personal_of, space_of
from app.modules.mail.gmail import reaching
from app.modules.mail.models import Mailbox, MailboxKind, MailboxState
from app.modules.mail.provider import Access, Endpoint, Security
from app.modules.mail.providers import PROVIDERS
from app.modules.mail.repository import MailboxRepository

USABLE = frozenset({MailboxState.ACTIVE, MailboxState.FAILING})
NOT_FOUND = "mailbox.not_found"


@dataclass(frozen=True, slots=True)
class MailboxRef:
    id: uuid.UUID
    kind: str
    address: str | None
    space_id: uuid.UUID | None
    personal: bool
    route_version: int = 1  # the route the access was read for (task 12's backoff)
    owner_id: uuid.UUID | None = None  # a person's mailbox's person (R19M-6)


def ref_of(box: Mailbox) -> MailboxRef:
    return MailboxRef(
        box.id,
        box.kind,
        box.address,
        box.space_id,
        box.owner_id is not None,
        box.route_version,
        box.owner_id,
    )


async def reached(
    session: AsyncSession, actor: Actor, box: Mailbox | None, action: Action
) -> Mailbox:
    """`box` when the actor may act on it with `action` now (see the module's rules);
    else 404, never telling a real id from an unknown one."""
    if box is None or actor.principal.type != PrincipalType.USER:
        raise NotFound(code=NOT_FOUND)
    if box.owner_id is not None:
        if box.owner_id != actor.principal.id:
            raise NotFound(code=NOT_FOUND)
        return box
    assert box.space_id is not None
    if not await can(session, actor, Action.SPACE_READ, box.space_id):
        raise NotFound(code=NOT_FOUND)
    if action != Action.MAIL_MODERATE and not await can(session, actor, action, box.space_id):
        raise NotFound(code=NOT_FOUND)
    await require(session, actor, action, box.space_id)  # audits admin power
    return box


async def may_read(session: AsyncSession, actor: Actor, box: Mailbox | None) -> bool:
    """Whether `for_use` with `mail.read` would reach `box` now by its rights (its state
    aside, nothing audited): what a ticket's refs say as `can_open` (task 14)."""
    if box is None or actor.principal.type != PrincipalType.USER:
        return False
    if box.owner_id is not None:
        return box.owner_id == actor.principal.id and await can(session, actor, Action.MAIL_CONNECT)
    assert box.space_id is not None
    return await can(session, actor, Action.SPACE_READ, box.space_id) and await can(
        session, actor, Action.MAIL_READ, box.space_id
    )


async def for_use(
    session: AsyncSession, actor: Actor, mailbox_id: uuid.UUID, action: Action
) -> tuple[MailboxRef, Access]:
    repo = MailboxRepository(session, actor.org_id)
    box = await reached(session, actor, await repo.get(mailbox_id), action)
    if box.owner_id is not None and not await can(session, actor, Action.MAIL_CONNECT):
        raise NotFound(code=NOT_FOUND)  # her own only while she may connect (R11-5)
    state = box.shown_state
    if state not in USABLE:
        raise Conflict(code="mailbox.unavailable", details={"state": state.value})
    if box.kind not in PROVIDERS:
        raise Conflict(code="mailbox.provider_unavailable")
    connector = await connector_of(session, box)
    if connector is None:
        raise Conflict(code="mailbox.unavailable", details={"state": "needs_reconnect"})
    return ref_of(box), await of_mailbox(session, box, connector)


async def connector_of(
    session: AsyncSession, box: Mailbox, *, lock: bool = False
) -> Connector | None:
    if box.connector_id is None:
        return None
    if box.owner_id is not None:
        repo = personal_of(session, box.org_id, box.owner_id, Purpose.MAIL)
    else:
        assert box.space_id is not None
        repo = space_of(session, box.org_id, box.space_id, Purpose.MAIL)
    return await repo.get(box.connector_id, lock=lock)


async def of_mailbox(session: AsyncSession, box: Mailbox, connector: Connector) -> Access:
    if box.kind == MailboxKind.GMAIL:
        return await _gmail(session, box, connector)
    if box.kind != MailboxKind.IMAP:
        raise Conflict(code="mailbox.provider_unavailable")
    assert box.username is not None and box.imap_host is not None and box.smtp_host is not None
    assert box.imap_port is not None and box.smtp_port is not None
    return Access(
        kind="imap",
        username=box.username,
        secret=password_of(connector),
        imap=Endpoint(box.imap_host, box.imap_port, _security(box.imap_security)),
        smtp=Endpoint(box.smtp_host, box.smtp_port, _security(box.smtp_security)),
        address=box.address,
    )


def password_of(connector: Connector) -> SecretStr:
    try:
        return password_for(connector, Purpose.MAIL)
    except CredentialUnavailable:
        raise Conflict(code="mailbox.needs_reconnect") from None


async def _gmail(session: AsyncSession, box: Mailbox, connector: Connector) -> Access:
    try:
        google = await access_for(session, connector, Purpose.MAIL)
    except GoogleError:
        raise Conflict(code="mailbox.needs_reconnect") from None
    return Access(
        kind="gmail",
        username=box.address or "",
        address=box.address,
        google=replace(google, origins=reaching.ORIGINS),
    )


def _security(value: str | None) -> Security:
    if value == "tls":
        return "tls"
    if value == "starttls":
        return "starttls"
    raise ValueError("a stored security is tls or starttls")
