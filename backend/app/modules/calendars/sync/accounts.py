"""A person's accounts at calendar providers (plan M10 decisions 12, 13 and 18, task
13c). Links and remote calendars: `links.py`.

- Every account is its person's alone: anyone else's id, an admin's included, answers
  404 `calendar_sync.account_not_found`, at the cost of an unknown one (one statement
  scoped by her id). Lists, reading and disconnecting need only that she is a person
  (they work while the switch is off, as feeds do); connecting, a new access and sync
  now need `calendar.sync` (403 `auth.permission_denied`).
- `discover` (CalDAV, task 15): the origin an address leads to, found without
  credentials, which the person confirms before her password is sent
  (`caldav_connect.discover`). It and a CalDAV `connect` count against the remote
  limit (`remote_limit.count`, review R15-8) before a server is asked.
- `connect`: the access is stored through `purposes.create_personal` (`enc:`, purpose
  `calendar`, audited `connector.created` with its origin). CalDAV: the confirmed
  origins (`caldav_connect.checked_origins`: https, plain http and private addresses
  only where `HERD_CALENDAR_ALLOWED_HOSTS` names the host) and a header connector
  `Authorization` holding `base64(user:password)` (RFC 7617; the provider sends it as
  `Basic`), stored only once the server passed `caldav_connect.verify` (its calendars
  on confirmed origins, `sync-collection`, the password taken); due at once.
  Google: a connector through a calendar app of the organisation, origin
  `GOOGLE_ORIGIN`; the account waits (`needs_reconnect`) for her consent, `authorize`
  starts the OAuth flow (`oauth/flow.py`, the purpose's extra parameters), whose end
  resumes it (`standing.access_restored`). At most `MAX_ACCOUNTS` (5) per person
  (409 `calendar_sync.account_limit`, review R13c-3): judged before the server is
  asked and again under a lock of hers after it (`verify` commits; R15-8). A missing
  `HERD_SECRET_KEY` is 422 `secrets.key_missing` before her password is sent.
  Audited `calendar.account_connected`.
- `set_access`: a CalDAV account's new app password, at the account's version (409
  `calendar_sync.account_version_conflict`); a refused account is synced again. Her
  own pause: `pausing.py`.
- `sync_now`: due at once (never before a provider's wait or a failure's backoff)
  through `changing.changed`, its lease let go and its version raised (review
  M10c-B-1); only a syncing account (409 `calendar_sync.not_syncing`).
- `disconnect`: its mirror copies deleted at the provider first, while its access
  works and within the request's limits (`disconnecting.py`, task 16, review R16-5;
  the rest stays there), then every link let go (`releasing.release`, the events kept
  as a local calendar or removed, as asked), then the connector deleted (an OAuth one
  revoked at its provider after the commit): the account, its conflicts and its
  notification go with it. Audited `calendar.account_disconnected`.

Locks (review R13c-2): the connector before its account (`set_access`, `disconnect`,
as a calendar app's move and the end of an OAuth flow take them), then the account's
links, their event links and calendars (`releasing.py`): connector → account → link →
event link → calendar everywhere. A change raises the account's version and lets its
lease go (`changing.changed`, R13c-1).
"""

import uuid
from collections.abc import Awaitable, Callable, Mapping

from sqlalchemy.ext.asyncio import AsyncSession

from app.core import pagination, secrets
from app.core.access import Action, Actor, require
from app.core.clock import SYSTEM_CLOCK, Clock
from app.core.errors import Conflict, Forbidden, NotFound, ValidationFailed
from app.core.pagination import PageParams, decode_id_cursor
from app.core.principal import PrincipalType
from app.core.repository import advisory_xact_lock
from app.modules.audit.recorder import record
from app.modules.calendars.sync import caldav_connect, remote_limit, standing
from app.modules.calendars.sync.account_repository import SYNCING, AccountRepository
from app.modules.calendars.sync.caldav.discovery import Found
from app.modules.calendars.sync.caldav_connect import basic_secret
from app.modules.calendars.sync.changing import changed
from app.modules.calendars.sync.disconnecting import delete_copies_first, withdraw_copies
from app.modules.calendars.sync.models import AccountState, CalendarAccount, Provider
from app.modules.calendars.sync.provider import SyncProvider, Verifies
from app.modules.calendars.sync.providers import PROVIDERS
from app.modules.calendars.sync.releasing import release
from app.modules.calendars.sync.schemas import AccessIn, AccountCreate
from app.modules.connectors import purposes
from app.modules.connectors.models import AuthKind, ConnectorScope, Purpose
from app.modules.connectors.repository import delete_connectors, personal_of
from app.modules.oauth.flow import FlowService
from app.modules.oauth.repository import ClientRepository
from app.modules.oauth.revocation import schedule_revocation

GOOGLE_ORIGIN = "https://www.googleapis.com"
MAX_ACCOUNTS = 5  # per person (review R13c-3)
TARGET = "calendar_account"


def account_not_found() -> NotFound:
    return NotFound(code="calendar_sync.account_not_found")


def person_only(actor: Actor) -> None:
    if actor.principal.type != PrincipalType.USER:
        raise Forbidden(code="auth.permission_denied")


class AccountService:
    def __init__(
        self,
        session: AsyncSession,
        clock: Clock = SYSTEM_CLOCK,
        *,
        between: Callable[[], Awaitable[None]] | None = None,
        providers: Mapping[str, SyncProvider] = PROVIDERS,
    ) -> None:
        self.session = session
        self.clock = clock
        self.between = between  # ends the caller's transaction before a server is asked
        self.providers = providers

    def _repo(self, actor: Actor) -> AccountRepository:
        return AccountRepository(self.session, actor.org_id)

    async def own(
        self, actor: Actor, account_id: uuid.UUID, *, lock: bool = False
    ) -> CalendarAccount:
        person_only(actor)
        found = await self._repo(actor).own(account_id, actor.principal.id, lock=lock)
        if found is None:
            raise account_not_found()
        return found

    async def connect(self, actor: Actor, data: AccountCreate) -> CalendarAccount:
        person_only(actor)
        await require(self.session, actor, Action.CALENDAR_SYNC)
        await self._within_limit(actor)  # at the limit nothing is asked (R15-8)
        if data.provider == "caldav":
            assert data.username is not None and data.password is not None
            origins = caldav_connect.checked_origins(data.origins)
            secret = basic_secret(data.username, data.password)
            secrets.encrypt(secret.get_secret_value())  # no key: nothing is sent first
            provider = self.providers.get(Provider.CALDAV)
            if isinstance(provider, Verifies):
                await remote_limit.count(self.session, actor)  # R15-8 (R13c-4)
            await caldav_connect.verify(provider, origins, secret, self.between)
            await self._within_limit(actor, lock=True)  # `verify` committed: again
            connector = await purposes.create_personal(
                self.session,
                actor,
                purpose=Purpose.CALENDAR,
                kind=AuthKind.HEADER,
                origin=origins[0],
                secret=secret,
                header_name="Authorization",
                plain_http=origins[0].startswith("http://"),
            )
            state = AccountState.ACTIVE
        else:
            await self._within_limit(actor, lock=True)
            origins = [GOOGLE_ORIGIN]
            connector = await purposes.create_personal(
                self.session,
                actor,
                purpose=Purpose.CALENDAR,
                kind=AuthKind.OAUTH,
                origin=GOOGLE_ORIGIN,
                oauth_client_id=data.oauth_client_id,
            )
            state = AccountState.NEEDS_RECONNECT  # until her consent
        account = CalendarAccount(
            org_id=actor.org_id,
            user_id=actor.principal.id,
            provider=Provider(data.provider),
            connector_id=connector.id,
            origins=origins,
            state=state,
            next_sync_at=self.clock.now(),
            version=1,
        )
        await self._repo(actor).add(account)
        details = {"provider": data.provider, "connector_id": str(connector.id)}
        await record(self.session, actor, "calendar.account_connected", TARGET, account.id, details)
        return account

    async def _within_limit(self, actor: Actor, *, lock: bool = False) -> None:
        """Below `MAX_ACCOUNTS` (R13c-3); `lock`: counted under her lock, held to the
        commit that stores the account."""
        if lock:
            await advisory_xact_lock(self.session, f"calendar-accounts:{actor.principal.id}")
        if await self._repo(actor).count_own(actor.principal.id) >= MAX_ACCOUNTS:
            raise Conflict(code="calendar_sync.account_limit")

    async def discover(self, actor: Actor, url: str) -> Found:
        """The origin a CalDAV address leads to, found without any credentials, for
        the person to confirm (`caldav_connect.discover`); counted against the remote
        limit (R15-8)."""
        person_only(actor)
        await require(self.session, actor, Action.CALENDAR_SYNC)
        await remote_limit.count(self.session, actor)
        if self.between is not None:
            await self.between()
        return await caldav_connect.discover(url)

    async def list(self, actor: Actor, params: PageParams) -> pagination.Page[CalendarAccount]:
        person_only(actor)
        after = decode_id_cursor(params.cursor) if params.cursor else None
        rows = await self._repo(actor).own_page(actor.principal.id, after, params.limit + 1)
        return pagination.id_page(rows, params.limit, lambda a: a.id)

    async def authorize(
        self, actor: Actor, account_id: uuid.UUID, session_id: uuid.UUID | None
    ) -> str:
        """The address of the provider's consent page for the account's OAuth access
        (422 `connector.not_oauth` for a CalDAV account)."""
        account = await self.own(actor, account_id)
        await require(self.session, actor, Action.CALENDAR_SYNC)
        return await FlowService(self.session).start(
            actor,
            session_id,
            ConnectorScope.PERSONAL,
            account.connector_id,
            purpose=Purpose.CALENDAR,
        )

    async def set_access(
        self, actor: Actor, account_id: uuid.UUID, data: AccessIn
    ) -> CalendarAccount:
        found = await self.own(actor, account_id)
        await require(self.session, actor, Action.CALENDAR_SYNC)
        repo = await purposes.personal_repository(self.session, actor, Purpose.CALENDAR)
        connector = await repo.get(found.connector_id, lock=True)  # before the account
        account = await self.own(actor, account_id, lock=True)
        if account.version != data.version:
            raise Conflict(
                code="calendar_sync.account_version_conflict",
                details={"current_version": account.version},
            )
        if connector is None or connector.auth_kind != AuthKind.HEADER:
            raise ValidationFailed(code="calendar_sync.not_caldav")
        secret = basic_secret(data.username, data.password)
        connector.secret_ref = secrets.encrypt(secret.get_secret_value())
        connector.version += 1
        if account.state != AccountState.NEEDS_RECONNECT:
            changed(account, self.clock.now())  # a refused one by `access_restored`
        await self.session.flush()
        await record(self.session, actor, "connector.secret_set", "connector", connector.id)
        await standing.access_restored(self.session, actor.org_id, connector.id, self.clock.now())
        return account

    async def sync_now(self, actor: Actor, account_id: uuid.UUID) -> CalendarAccount:
        """Due at once (never before `not_before`) and its lease let go, as every change
        of an account (`changing.changed`): a worker that stopped mid-round keeps no
        one waiting for its lease, and a round still running writes nothing more
        (review M10c-B-1)."""
        account = await self.own(actor, account_id, lock=True)
        await require(self.session, actor, Action.CALENDAR_SYNC)
        if account.state not in SYNCING:
            raise Conflict(code="calendar_sync.not_syncing")
        changed(account, self.clock.now())
        await self.session.flush()
        return account

    async def disconnect(self, actor: Actor, account_id: uuid.UUID, *, keep_events: bool) -> None:
        found = await self.own(actor, account_id)
        connectors = personal_of(self.session, actor.org_id, actor.principal.id, Purpose.CALENDAR)
        if self.between is not None:  # its copies first, while its access works (R16-5)
            held = await connectors.get(found.connector_id, lock=True)  # before the account
            locked = await self.own(actor, account_id, lock=True)
            link_ids = [link.id for link in await self._repo(actor).links_of(locked.id)]
            await withdraw_copies(self.session, actor, locked, link_ids, self.clock.now())
            provider = self.providers.get(locked.provider)
            await delete_copies_first(self.session, actor, locked, held, provider, self.between)
        connector = await connectors.get(found.connector_id, lock=True)  # before the account
        account = await self.own(actor, account_id, lock=True)
        repo = self._repo(actor)
        links = await repo.links_of(account.id)
        for link in links:
            await release(self.session, actor, link, keep_events=keep_events)
        details = {"provider": account.provider, "links": len(links), "keep_events": keep_events}
        await record(
            self.session, actor, "calendar.account_disconnected", TARGET, account.id, details
        )
        if connector is None:  # its foreign key keeps it; gone only with the account
            await repo.delete(account)
            return
        if connector.oauth_client_id is not None:
            clients = ClientRepository(self.session, actor.org_id, Purpose.CALENDAR)
            client = await clients.get(connector.oauth_client_id)
            if client is not None:
                schedule_revocation(self.session, connector, client)
        await delete_connectors(self.session, [connector])  # the account goes with it
