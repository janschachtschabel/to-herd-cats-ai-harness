"""Changing a mailbox, "Neu verbinden" and "Prüfen" (plan M11 decision 3, task 11).

- `update`: a label or the sent copy (`file_sent`) is written at `version`. A new route
  (user name, password, or a host, port or security of either server) is checked at
  the servers first, as connecting is (`checking`): a new host, port or security needs
  the password again (422 `mailbox.secret_required`: a secret goes only to the origin
  it was given for); then, the switch held, the row locked at `version` again, the new
  values written, a new password into a new connector (the old one deleted after the
  row, M11's lock order), `route_version` raised (a release of a send binds it, task
  13; while a send is running, a draft `sending` and not stale, the change, "Neu
  verbinden" too, is refused with 409 `mailbox.sending`, review R13-1),
  a pause by failures and a refusal of the credentials cleared.
  `address` is no field: another address is another mailbox. `intake` (a space's
  mailbox, task 15b) is switched by `intake_switch.py`. Audited `mail.changed` (field
  names).
- `reconnect` keeps the row (decision 3): an IMAP mailbox with its password (checked
  first), a Gmail one by a new consent (`oauth_client_id` only when its access went,
  else 422 `mailbox.app_required`); `route_version` rises.
- `check` ("Prüfen", `mail.moderate` for a space's): asks the servers with the stored
  access. Success resumes a mailbox paused by failures or refused before; a refusal
  of the credentials turns it `needs_reconnect`; any other failure is only noted
  (`last_code`). `version` rises only when the state changes. Like connecting, it
  needs `mail.connect` (the switch on, the person held FOR SHARE before the row, at
  the start and again before the write; review R11-2): while mail is off nothing is
  asked or resumed (403). A mailbox the switch or a deactivation paused is not asked
  (409 `mailbox.paused`), nor one without its access (409 `mailbox.needs_reconnect`).
  A route changed meanwhile writes nothing.
- `reconnect` holds the switch before it locks the row, for both kinds (M11's lock
  order: switch → mailbox → connector; review R11-4)."""

import uuid
from typing import Any

from pydantic import SecretStr
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.access import Action, Actor
from app.core.errors import Conflict, ValidationFailed
from app.modules.audit.recorder import record
from app.modules.connectors import reach
from app.modules.connectors.credentials import password_ref
from app.modules.connectors.models import Purpose
from app.modules.connectors.repository import delete_connectors
from app.modules.mail import access, checking, draft_reach, endpoints, intake_switch, notifications
from app.modules.mail import live as mail_live
from app.modules.mail.ai_switch import switch_ai
from app.modules.mail.draft_models import SEND_STALE
from app.modules.mail.draft_repository import DraftRepository
from app.modules.mail.mailbox_rules import (
    Between,
    hold_switch,
    lock_reached,
    reach_locked,
    user_name,
)
from app.modules.mail.mailboxes import (
    CONNECTED,
    Started,
    hosts_of,
    oauth_connector,
    scope_of,
    store_password,
)
from app.modules.mail.models import Mailbox, MailboxKind, MailboxState, PauseCode
from app.modules.mail.provider import Access, Endpoint, MailFailed, NotAuthorized
from app.modules.mail.providers import provider_for
from app.modules.mail.repository import MailboxRepository
from app.modules.mail.schemas import MailboxChangeIn, MailboxReconnectIn
from app.modules.oauth.flow import FlowService

CHANGED = "mail.changed"
_ROUTE = (
    "username",
    "imap_host",
    "imap_port",
    "imap_security",
    "smtp_host",
    "smtp_port",
    "smtp_security",
)
_RESTING = frozenset({PauseCode.SWITCH_OFF, PauseCode.USER_DEACTIVATED})


async def _not_sending(session: AsyncSession, box: Mailbox) -> None:
    """A new route only while no send is running (a `sending` draft not yet stale; its
    row is locked: a send begins under the same lock, M11's lock order 3)."""
    since = draft_reach.CLOCK.now() - SEND_STALE
    if await DraftRepository(session, box.org_id).any_sending(box.id, since):
        raise Conflict(code="mailbox.sending")


def _settle(box: Mailbox, failed: MailFailed | None) -> bool:
    """The state a check's outcome leaves; True when it changed (version + 1)."""
    if box.pause_code in _RESTING:
        return False
    before = (box.state, box.pause_code)
    if failed is None:
        box.state, box.pause_code, box.last_code = MailboxState.ACTIVE.value, None, None
        intake_switch.checked(box)  # the intake's failures forgotten, due again
    elif isinstance(failed, NotAuthorized):
        box.state, box.pause_code = MailboxState.NEEDS_RECONNECT.value, None
        box.last_code = failed.code
    else:
        box.last_code = failed.code
    return (box.state, box.pause_code) != before


def _route_values(wanted: dict[str, Any]) -> dict[str, Any]:
    """The route as it would be, in its one spelling."""
    imap = endpoints.normalise(
        wanted["imap_host"], wanted["imap_port"], wanted["imap_security"], "imap"
    )
    smtp = endpoints.normalise(
        wanted["smtp_host"], wanted["smtp_port"], wanted["smtp_security"], "smtp"
    )
    return {
        "username": user_name(wanted["username"]),
        "imap_host": imap.host,
        "imap_port": imap.port,
        "imap_security": imap.security,
        "smtp_host": smtp.host,
        "smtp_port": smtp.port,
        "smtp_security": smtp.security,
    }


class MailboxChanges:
    def __init__(self, session: AsyncSession, *, between: Between | None = None) -> None:
        self.session = session
        self.between: Between = between or session.commit

    async def _reach(self, actor: Actor, mailbox_id: uuid.UUID) -> None:
        """404 for a mailbox she may not moderate, before anything is held."""
        repo = MailboxRepository(self.session, actor.org_id)
        await access.reached(self.session, actor, await repo.get(mailbox_id), Action.MAIL_MODERATE)

    async def _route_checked(self, actor: Actor, given: Access, box_id: uuid.UUID) -> None:
        """The check limit, the transaction ended, the servers asked; a failure is
        the answer."""
        await checking.count(self.session, actor)
        await self.between()
        failed = await checking.ask(provider_for(MailboxKind.IMAP), given, box_id, actor)
        if failed is not None:
            raise checking.refusal(failed)

    async def _new_password(
        self, actor: Actor, box: Mailbox, imap: Endpoint, password: SecretStr
    ) -> None:
        """The new password in a new connector; the old one (locked after the row)
        deleted."""
        old = await access.connector_of(self.session, box, lock=True)
        made = await store_password(self.session, actor, box, endpoints.origin(imap), password)
        box.connector_id = made.id
        await self.session.flush()
        if old is not None:
            await delete_connectors(self.session, [old])

    async def update(self, actor: Actor, mailbox_id: uuid.UUID, data: MailboxChangeIn) -> Mailbox:
        box = await reach_locked(
            self.session, actor, mailbox_id, Action.MAIL_MODERATE, version=data.version
        )
        given = data.model_dump(exclude_unset=True, exclude={"version", "password"})
        route = {k: v for k, v in given.items() if k in _ROUTE and v is not None}
        if box.kind != MailboxKind.IMAP and (route or data.password is not None):
            raise ValidationFailed(code="mailbox.imap_only")
        values: dict[str, Any] = {}
        if route or data.password is not None:
            values = _route_values({**{n: getattr(box, n) for n in _ROUTE}, **route})
        changed = [k for k, v in values.items() if getattr(box, k) != v]
        for name in ("label", "file_sent"):
            if given.get(name) is not None and getattr(box, name) != given[name]:
                changed.append(name)
                values[name] = given[name]
        moved = any(k.endswith(("_host", "_port", "_security")) for k in changed)
        if moved and data.password is None:
            raise ValidationFailed(code="mailbox.secret_required")
        rerouted = data.password is not None or "username" in changed
        if rerouted:
            box = await self._checked_route(actor, box, values, data.password, data.version)
        for name in changed:
            setattr(box, name, values[name])
        if data.intake is not None and intake_switch.switch(box, data.intake):
            changed.append("intake")
        if data.ai_access is not None and switch_ai(box, data.ai_access):
            changed.append("ai_access")
        if data.password is not None:
            changed.append("password")
        if not changed:
            return box
        if rerouted:
            box.route_version += 1
            _settle(box, None)
        box.version += 1
        intake_switch.changed(box)
        await self.session.flush()
        details = {"fields": sorted(changed)}
        await record(self.session, actor, CHANGED, "mailbox", box.id, details)
        await mail_live.changed(self.session, box, actor)
        return box

    async def _checked_route(
        self,
        actor: Actor,
        box: Mailbox,
        values: dict[str, Any],
        password: SecretStr | None,
        version: int,
    ) -> Mailbox:
        """The new route asked at the servers; the row again, locked at `version`
        and no draft of it `sending` (409 `mailbox.sending`); a new password stored."""
        await reach.require_use(self.session, actor, Purpose.MAIL)
        imap = Endpoint(values["imap_host"], values["imap_port"], values["imap_security"])
        smtp = Endpoint(values["smtp_host"], values["smtp_port"], values["smtp_security"])
        if password is None:
            connector = await access.connector_of(self.session, box)
            if connector is None:
                raise ValidationFailed(code="mailbox.secret_required")
            secret = access.password_of(connector)
        else:
            password_ref(password)  # no key: 422 before it goes out
            secret = password
        given = Access(
            kind="imap", username=values["username"], secret=secret, imap=imap, smtp=smtp
        )
        await self._route_checked(actor, given, box.id)
        await hold_switch(self.session, actor)
        box = await reach_locked(self.session, actor, box.id, Action.MAIL_MODERATE, version=version)
        await _not_sending(self.session, box)
        if password is not None:
            await self._new_password(actor, box, imap, password)
        return box

    async def reconnect(
        self,
        actor: Actor,
        session_id: uuid.UUID | None,
        mailbox_id: uuid.UUID,
        data: MailboxReconnectIn,
    ) -> Started:
        await self._reach(actor, mailbox_id)
        await hold_switch(self.session, actor)  # before the row: M11's lock order (R11-4)
        box = await lock_reached(self.session, actor, mailbox_id, version=data.version)
        if box.kind == MailboxKind.GMAIL:
            return await self._reconsent(actor, session_id, box, data.oauth_client_id)
        if data.password is None:
            raise ValidationFailed(code="mailbox.secret_required")
        values = {name: getattr(box, name) for name in _ROUTE}
        box = await self._checked_route(actor, box, values, data.password, data.version)
        box.route_version += 1
        box.version += 1
        intake_switch.changed(box)
        _settle(box, None)
        await self.session.flush()
        details = {**hosts_of(box), "again": True}
        await record(self.session, actor, CONNECTED, "mailbox", box.id, details)
        await mail_live.changed(self.session, box, actor)
        return Started(box, None)

    async def _reconsent(
        self,
        actor: Actor,
        session_id: uuid.UUID | None,
        box: Mailbox,
        oauth_client_id: uuid.UUID | None,
    ) -> Started:
        """A new consent; the switch is held already (`reconnect`)."""
        await _not_sending(self.session, box)
        if box.connector_id is None:
            if oauth_client_id is None:
                raise ValidationFailed(code="mailbox.app_required")
            made = await oauth_connector(self.session, actor, box, oauth_client_id)
            box.connector_id = made.id
        box.route_version += 1
        box.version += 1
        intake_switch.changed(box)
        await self.session.flush()
        await mail_live.changed(self.session, box, actor)
        url = await FlowService(self.session).start(
            actor, session_id, scope_of(box), box.connector_id, purpose=Purpose.MAIL
        )
        return Started(box, url)

    async def check(self, actor: Actor, mailbox_id: uuid.UUID) -> Mailbox:
        await self._reach(actor, mailbox_id)
        await hold_switch(self.session, actor)  # mail off: nothing is asked (R11-2)
        box = await lock_reached(self.session, actor, mailbox_id)
        if box.pause_code in _RESTING:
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
        if box.pause_code in _RESTING or (box.route_version, box.connector_id) != seen:
            return box  # another route meanwhile: this answer is not its
        usable = box.state in access.USABLE
        if _settle(box, failed):
            box.version += 1
            intake_switch.changed(box)
        await self.session.flush()
        if usable and isinstance(failed, NotAuthorized):  # refused now: told (task 15a)
            await notifications.paused(self.session, box, failed.code)
        await mail_live.changed(self.session, box, actor)
        return box
