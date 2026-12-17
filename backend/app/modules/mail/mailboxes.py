"""Mailboxes (plan M11 decision 3, task 11): connect one for oneself or for a team or
open space, list, disconnect; the administration's overview. Changing, "Neu verbinden"
and "Prüfen": `mailbox_changes.py`.

- Connecting an IMAP mailbox (`connect_imap`) runs in three steps, so nothing is held
  while a server answers (I5): the rights (her `mail.connect`; for a space
  `mail.moderate` there, never a personal space: 422 `connector.space_invalid`), the
  servers' spelling (`endpoints.normalise`), the address, the secret key, the count
  (409 `mailbox.limit`) and the check limit (`checking.count`) are judged, and the
  transaction ends (`between`); the servers are asked (`checking.ask`; a failure is
  the answer, nothing stored); then, with the switch held FOR SHARE, the rights judged
  again and the count again under the owner's advisory lock (`mailboxes:<id>`), the
  password connector (`enc:` only, its origin the IMAP server's) and the row are made,
  `active`, audited `mail.connected` (ids, kind and hosts, never the address).
- Connecting Gmail (`connect_gmail`) makes the row waiting for the consent
  (`needs_reconnect`, no address yet) with an OAuth connector through a mail app of
  the organisation; the flow's end (`gmail_consent.py`) learns the address.
- Lists filter with `member_space_ids`, never by admin power: `readable` holds her own
  and the team mailboxes of the spaces she belongs to and holds `mail.read` in.
- Disconnecting needs only the right to manage it (her own; a space's
  `mail.moderate`), not the switch (review M11 R1-4): `ending.release`; while a send
  of it may still run, 409 `mailbox.sending` (`mailbox_rules.not_sending`, review M11b
  MB-3: else the mail leaves, its draft goes with the mailbox and the sender hears 404).
- The administration (`mail.manage`) sees every mailbox's ownership, host and state
  (`MailboxAdminOut`) and may disconnect it (audited `by_admin`; a send running: 409
  as above), never use it."""

import uuid
from dataclasses import dataclass

from pydantic import SecretStr
from sqlalchemy.ext.asyncio import AsyncSession
from uuid_utils.compat import uuid7

from app.core.access import Action, Actor, member_space_ids, require, space_ids_with
from app.core.errors import Conflict, NotFound, ValidationFailed
from app.core.pagination import Page, PageParams, decode_id_cursor, id_page
from app.modules.audit.recorder import record
from app.modules.connectors import purposes, reach
from app.modules.connectors.credentials import password_ref
from app.modules.connectors.models import AuthKind, Connector, ConnectorScope, Purpose
from app.modules.mail import checking, draft_reach, ending, endpoints
from app.modules.mail import live as mail_live
from app.modules.mail.access import NOT_FOUND
from app.modules.mail.mailbox_rules import (
    Between,
    address_of,
    hold_switch,
    not_sending,
    reach_locked,
)
from app.modules.mail.mailbox_rules import user_name as checked_user_name
from app.modules.mail.models import (
    GMAIL_LABEL,
    LABEL_MAX,
    MAX_PERSONAL,
    MAX_SPACE,
    Mailbox,
    MailboxKind,
    MailboxState,
)
from app.modules.mail.provider import Access
from app.modules.mail.providers import provider_for
from app.modules.mail.repository import MailboxRepository
from app.modules.mail.schemas import MailboxGmailIn, MailboxImapIn
from app.modules.oauth.flow import FlowService
from app.modules.spaces.models import SpaceKind
from app.modules.spaces.repository import SpaceRepository

GMAIL_ORIGIN = "https://gmail.googleapis.com"
CONNECTED = "mail.connected"


@dataclass(frozen=True, slots=True)
class Started:
    mailbox: Mailbox
    authorization_url: str | None


def hosts_of(box: Mailbox) -> dict[str, object]:
    """What an audit entry may say of a mailbox: ids, kind and hosts, never the address."""
    details: dict[str, object] = {"ownership": box.ownership.value, "kind": box.kind}
    if box.space_id is not None:
        details["space_id"] = str(box.space_id)
    if box.imap_host is not None:
        details["imap_host"], details["smtp_host"] = box.imap_host, box.smtp_host
    return details


async def store_password(
    session: AsyncSession, actor: Actor, box: Mailbox, imap: str, password: SecretStr
) -> Connector:
    """A new password connector of the mailbox's owner, kept for its IMAP server."""
    if box.space_id is not None:
        return await purposes.create_for_space(
            session,
            actor,
            purpose=Purpose.MAIL,
            space_id=box.space_id,
            kind=AuthKind.PASSWORD,
            origin=imap,
            secret=password,
        )
    return await purposes.create_personal(
        session, actor, purpose=Purpose.MAIL, kind=AuthKind.PASSWORD, origin=imap, secret=password
    )


class MailboxService:
    def __init__(self, session: AsyncSession, *, between: Between | None = None) -> None:
        self.session = session
        self.between: Between = between or session.commit

    def _repo(self, actor: Actor) -> MailboxRepository:
        return MailboxRepository(self.session, actor.org_id)

    async def _owner(self, actor: Actor, space_id: uuid.UUID | None) -> uuid.UUID:
        """The space's rights (unseen 404, `mail.moderate` 403, a personal space 422)
        then her `mail.connect`; the owner the count is kept under."""
        if space_id is None:
            await reach.require_use(self.session, actor, Purpose.MAIL)
            return actor.principal.id
        await reach.space_repository(self.session, actor, Purpose.MAIL, space_id, connecting=False)
        await reach.require_use(self.session, actor, Purpose.MAIL)
        space = await SpaceRepository(self.session).get(actor.org_id, space_id)
        if space is None or space.kind == SpaceKind.PERSONAL:
            raise ValidationFailed(code="connector.space_invalid")
        return space_id

    async def _room(self, actor: Actor, space_id: uuid.UUID | None) -> None:
        owner = None if space_id is not None else actor.principal.id
        limit = MAX_SPACE if space_id is not None else MAX_PERSONAL
        if await self._repo(actor).count_of(owner_id=owner, space_id=space_id) >= limit:
            raise Conflict(code="mailbox.limit", details={"limit": limit})

    async def connect(
        self,
        actor: Actor,
        session_id: uuid.UUID | None,
        data: MailboxImapIn | MailboxGmailIn,
        *,
        space_id: uuid.UUID | None = None,
    ) -> Started:
        if isinstance(data, MailboxGmailIn):
            return await self.connect_gmail(
                actor, session_id, data.oauth_client_id, data.label, space_id=space_id
            )
        return Started(await self.connect_imap(actor, data, space_id=space_id), None)

    async def connect_imap(
        self, actor: Actor, data: MailboxImapIn, *, space_id: uuid.UUID | None = None
    ) -> Mailbox:
        owner = await self._owner(actor, space_id)
        imap = endpoints.normalise(data.imap_host, data.imap_port, data.imap_security, "imap")
        smtp = endpoints.normalise(data.smtp_host, data.smtp_port, data.smtp_security, "smtp")
        address = address_of(data.address)
        username = checked_user_name(data.username or address)
        password_ref(data.password)  # no key: 422 before anything goes
        await self._room(actor, space_id)
        await checking.count(self.session, actor)
        box_id = uuid.UUID(str(uuid7()))
        await self.between()
        given = Access(kind="imap", username=username, secret=data.password, imap=imap, smtp=smtp)
        failed = await checking.ask(provider_for(MailboxKind.IMAP), given, box_id, actor)
        if failed is not None:
            raise checking.refusal(failed)
        await hold_switch(self.session, actor)
        await self._owner(actor, space_id)
        await self._repo(actor).hold_owner(owner)
        await self._room(actor, space_id)
        box = Mailbox(
            id=box_id,
            org_id=actor.org_id,
            owner_id=None if space_id is not None else actor.principal.id,
            space_id=space_id,
            kind=MailboxKind.IMAP.value,
            address=address,
            label=data.label or address[:LABEL_MAX],  # an address may be longer, R11-3
            username=username,
            imap_host=imap.host,
            imap_port=imap.port,
            imap_security=imap.security,
            smtp_host=smtp.host,
            smtp_port=smtp.port,
            smtp_security=smtp.security,
            file_sent=data.file_sent
            if data.file_sent is not None
            else not endpoints.files_sent_itself(smtp.host),
            state=MailboxState.ACTIVE.value,
        )
        connector = await store_password(
            self.session, actor, box, endpoints.origin(imap), data.password
        )
        box.connector_id = connector.id
        await self._repo(actor).add(box)
        await record(self.session, actor, CONNECTED, "mailbox", box.id, hosts_of(box))
        await mail_live.changed(self.session, box, actor)
        return box

    async def connect_gmail(
        self,
        actor: Actor,
        session_id: uuid.UUID | None,
        oauth_client_id: uuid.UUID,
        label: str | None = None,
        *,
        space_id: uuid.UUID | None = None,
    ) -> Started:
        owner = await self._owner(actor, space_id)
        await hold_switch(self.session, actor)
        repo = self._repo(actor)
        await repo.hold_owner(owner)
        await self._room(actor, space_id)
        box = Mailbox(
            org_id=actor.org_id,
            owner_id=None if space_id is not None else actor.principal.id,
            space_id=space_id,
            kind=MailboxKind.GMAIL.value,
            label=label or GMAIL_LABEL,
            file_sent=False,  # Google files a sent mail itself
            state=MailboxState.NEEDS_RECONNECT.value,
        )
        connector = await oauth_connector(self.session, actor, box, oauth_client_id)
        box.connector_id = connector.id
        await repo.add(box)
        await mail_live.changed(self.session, box, actor)
        url = await FlowService(self.session).start(
            actor, session_id, scope_of(box), connector.id, purpose=Purpose.MAIL
        )
        return Started(box, url)

    async def readable(self, actor: Actor, params: PageParams) -> Page[Mailbox]:
        after = decode_id_cursor(params.cursor) if params.cursor else None
        rows = await self._repo(actor).readable_page(
            actor.principal.id,
            [member_space_ids(actor), space_ids_with(actor, Action.MAIL_READ)],
            after,
            params.limit + 1,
        )
        return id_page(rows, params.limit, lambda b: b.id)

    async def disconnect(self, actor: Actor, mailbox_id: uuid.UUID, version: int) -> None:
        box = await reach_locked(
            self.session, actor, mailbox_id, Action.MAIL_MODERATE, version=version
        )
        await not_sending(self.session, box, draft_reach.CLOCK.now())  # review M11b MB-3
        await ending.release(self.session, actor, [box], "disconnected")

    async def admin_list(self, actor: Actor, params: PageParams) -> Page[Mailbox]:
        await require(self.session, actor, Action.MAIL_MANAGE)
        after = decode_id_cursor(params.cursor) if params.cursor else None
        rows = await self._repo(actor).all_page(after, params.limit + 1)
        return id_page(rows, params.limit, lambda b: b.id)

    async def admin_disconnect(self, actor: Actor, mailbox_id: uuid.UUID) -> None:
        await require(self.session, actor, Action.MAIL_MANAGE)
        box = await self._repo(actor).get(mailbox_id, lock=True)
        if box is None:
            raise NotFound(code=NOT_FOUND)
        await not_sending(self.session, box, draft_reach.CLOCK.now())  # review M11b MB-3
        await ending.release(self.session, actor, [box], "by_admin")


def scope_of(box: Mailbox) -> ConnectorScope:
    return ConnectorScope.PERSONAL if box.owner_id is not None else ConnectorScope.SPACE


async def oauth_connector(
    session: AsyncSession, actor: Actor, box: Mailbox, oauth_client_id: uuid.UUID
) -> Connector:
    """A new OAuth connector of the mailbox's owner through a mail app."""
    if box.space_id is not None:
        return await purposes.create_for_space(
            session,
            actor,
            purpose=Purpose.MAIL,
            space_id=box.space_id,
            kind=AuthKind.OAUTH,
            origin=GMAIL_ORIGIN,
            oauth_client_id=oauth_client_id,
        )
    return await purposes.create_personal(
        session,
        actor,
        purpose=Purpose.MAIL,
        kind=AuthKind.OAUTH,
        origin=GMAIL_ORIGIN,
        oauth_client_id=oauth_client_id,
    )
