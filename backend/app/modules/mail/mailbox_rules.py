"""What every mailbox service checks (plan M11 decisions 3 to 5, task 11).

- `hold_switch`: the person and the switch read FOR SHARE (the first lock of M11's
  order) and `mail.connect` judged on them; agents never connect (403).
- `reach_locked`: the mailbox she may act on with the action (`access.reached`: a
  person's her own alone, a space's by its rights now; else 404), locked, at `version`
  when named (409 `mailbox.version_conflict` with the current one); `lock_reached` the
  second half alone, for a path that holds the switch after the 404 and before the
  row's lock.
- `address_of`: a mailbox's own address, `local@domain`, the domain in its one spelling
  (IDNA, lower case); a local part of printable ASCII without space, quotes, brackets
  or separators (422 `mailbox.address_invalid`).
- `not_sending`: 409 `mailbox.sending` while a send of the mailbox may still run (a
  draft `sending`, not stale at `now`; its row locked: a send begins under the same
  lock, M11's lock order 3): a new route, "Neu verbinden" (review R13-1) and a
  disconnect (review M11b MB-3: the draft would go with the mailbox while its mail
  leaves) wait for it.
- `Between`: what a service awaits to end its transaction before a server is asked
  (the router's `session.commit`, I5)."""

import uuid
from collections.abc import Awaitable, Callable
from datetime import datetime

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.access import Action, Actor
from app.core.errors import Conflict, Forbidden, NotFound, ValidationFailed
from app.core.principal import PrincipalType
from app.modules.connectors.origins import InvalidOrigin, host_spelling
from app.modules.integrations.repository import IntegrationSettingRepository
from app.modules.integrations.standing import Switch, may_connect
from app.modules.mail import access
from app.modules.mail.draft_models import SEND_STALE
from app.modules.mail.draft_repository import DraftRepository
from app.modules.mail.models import ADDRESS_MAX, Mailbox
from app.modules.mail.repository import MailboxRepository

type Between = Callable[[], Awaitable[None]]

_LOCAL_REFUSED = frozenset(' "(),:;<>@[\\]')


async def hold_switch(session: AsyncSession, actor: Actor) -> None:
    if actor.principal.type != PrincipalType.USER:
        raise Forbidden(code="auth.permission_denied")
    found = await IntegrationSettingRepository(session, actor.org_id).standing_held(
        actor.principal.id, Switch.MAIL
    )
    if found is None or not may_connect(found):
        raise Forbidden(code="auth.permission_denied")


async def reach_locked(
    session: AsyncSession,
    actor: Actor,
    mailbox_id: uuid.UUID,
    action: Action,
    *,
    version: int | None = None,
) -> Mailbox:
    repo = MailboxRepository(session, actor.org_id)
    await access.reached(session, actor, await repo.get(mailbox_id), action)
    return await lock_reached(session, actor, mailbox_id, version=version)


async def lock_reached(
    session: AsyncSession, actor: Actor, mailbox_id: uuid.UUID, *, version: int | None = None
) -> Mailbox:
    """The row `access.reached` gave in this transaction, locked (a path that holds the
    switch between the two, M11's lock order), at `version` when named."""
    locked = await MailboxRepository(session, actor.org_id).get(mailbox_id, lock=True)
    if locked is None:  # gone meanwhile
        raise NotFound(code=access.NOT_FOUND)
    if version is not None and locked.version != version:
        raise Conflict(code="mailbox.version_conflict", details={"current_version": locked.version})
    return locked


async def not_sending(session: AsyncSession, box: Mailbox, now: datetime) -> None:
    if await DraftRepository(session, box.org_id).any_sending(box.id, now - SEND_STALE):
        raise Conflict(code="mailbox.sending")


def address_of(given: str) -> str:
    local, at, domain = given.rpartition("@")
    refused = ValidationFailed(code="mailbox.address_invalid")
    if not at or not local or len(local) > 64:
        raise refused
    if not local.isascii() or any(c in _LOCAL_REFUSED or not c.isprintable() for c in local):
        raise refused
    try:
        spelled = host_spelling(domain)
    except InvalidOrigin:
        raise refused from None
    if spelled.startswith("[") or "." not in spelled:
        raise refused
    address = f"{local}@{spelled}"
    if len(address) > ADDRESS_MAX:
        raise refused
    return address


def user_name(given: str) -> str:
    """A user name for the sign-in: printable, no line break or NUL (422
    `mailbox.username_invalid`)."""
    if not given or not given.isprintable():
        raise ValidationFailed(code="mailbox.username_invalid")
    return given
