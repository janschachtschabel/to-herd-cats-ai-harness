"""OAuth clients (plan M8 task 8), managed with `ai.manage`; anyone else gets 404
`ai.not_found`, as for the other AI administration.

- Endpoints and the resource pass the egress rules when written (https, no
  credentials, query or fragment, no private or metadata address written as such;
  422 `oauth_client.url_not_allowed`); names are checked again when dialled.
- The client secret arrives as a value (stored `enc:`) or an `env:HERD_AI_*` name;
  `null` makes a public client. It is in no answer, audit entry or log line.
- A new authorization, token or revocation endpoint (any change of the address)
  disconnects every connector through the client before it takes effect: personal
  ones are revoked at the old endpoints and deleted, shared ones lose their tokens
  unless `keep_shared_connectors` (`connectors/moving.py`; module review M8 1,
  finding 4). The audit names how many.
- Purpose (plan M10 decision 18): the service serves one purpose, `mcp` unless named.
  The AI administration's routes manage `mcp` apps with `ai.manage` (404
  `ai.not_found` without it); the calendar's Google app is `calendar`, managed with
  `calendar.manage` (403 without it, task 13c's routes). An app of another purpose
  answers like an unknown id and is in no list; the moving rule holds for each.
- A client a connector or an MCP server names is not deleted (409
  `oauth_client.in_use`, `details.accounts` how many: a calendar app's accounts, whose
  people disconnect them, review M10b-C-4). Every write names the version it read (409
  `oauth_client.version_conflict`).
"""

import uuid
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.core import egress, secrets
from app.core.access import Actor
from app.core.errors import Conflict, NotFound, ValidationFailed
from app.core.pagination import Page, PageParams, decode_id_cursor, id_page
from app.modules.ai.schemas import SecretIn
from app.modules.audit.recorder import record
from app.modules.connectors import purposes
from app.modules.connectors.models import Purpose
from app.modules.connectors.moving import MOVING_ENDPOINTS, disconnect_client
from app.modules.oauth.discovery import Discovery, discover
from app.modules.oauth.models import OAuthClient
from app.modules.oauth.protocol import egress_for
from app.modules.oauth.repository import ClientRepository
from app.modules.oauth.schemas import URL_FIELDS, ClientCreate, ClientUpdate

_FIELDS = (
    "name",
    "authorization_endpoint",
    "token_endpoint",
    "revocation_endpoint",
    "client_id",
    "token_auth",
    "scopes",
    "resource",
    "issuer",
    "issuer_in_response",
)


def client_not_found() -> NotFound:
    return NotFound(code="oauth_client.not_found")


class ClientService:
    def __init__(self, session: AsyncSession, purpose: Purpose = Purpose.MCP) -> None:
        self.session = session
        self.purpose = purpose

    async def _repo(self, actor: Actor) -> ClientRepository:
        manage = purposes.rule_for(self.purpose).manage
        await purposes.require_right(self.session, actor, self.purpose, manage)
        return ClientRepository(self.session, actor.org_id, self.purpose)

    async def list(self, actor: Actor, params: PageParams) -> Page[OAuthClient]:
        repo = await self._repo(actor)
        after = decode_id_cursor(params.cursor) if params.cursor else None
        rows = await repo.page(after, params.limit + 1)
        return id_page(rows, params.limit, lambda c: c.id)

    async def discover(self, actor: Actor, url: str) -> Discovery:
        """A proposal from an MCP server's address; nothing is stored."""
        await self._repo(actor)
        _check_url(url)
        await self.session.commit()  # nothing held while foreign servers answer (AU7-4)
        return await discover(url)

    async def get(self, actor: Actor, client_id: uuid.UUID) -> OAuthClient:
        repo = await self._repo(actor)
        return _found(await repo.get(client_id))

    async def create(self, actor: Actor, data: ClientCreate) -> OAuthClient:
        repo = await self._repo(actor)
        for name in URL_FIELDS:
            _check_url(getattr(data, name))
        await repo.lock_names()
        if await repo.name_taken(data.name):
            raise Conflict(code="oauth_client.name_taken")
        made = OAuthClient(
            org_id=actor.org_id,
            purpose=self.purpose,
            **{name: getattr(data, name) for name in _FIELDS},
            client_secret_ref=_secret_ref(data.client_secret),
        )
        _check_issuer(made)
        client = await repo.add(made)
        details = {"secret": _kind(client.client_secret_ref), "token_auth": client.token_auth}
        if self.purpose != Purpose.MCP:
            details["purpose"] = self.purpose.value
        await self._audit(actor, "oauth_client.created", client, details)
        return client

    async def update(self, actor: Actor, client_id: uuid.UUID, data: ClientUpdate) -> OAuthClient:
        repo = await self._repo(actor)
        if "name" in data.model_fields_set:
            await repo.lock_names()
        client = _found(await repo.get(client_id, lock=True))
        if client.version != data.version:
            raise Conflict(
                code="oauth_client.version_conflict",
                details={"current_version": client.version},
            )
        if data.name is not None and await repo.name_taken(data.name, other_than=client.id):
            raise Conflict(code="oauth_client.name_taken")
        moving = [
            name
            for name in MOVING_ENDPOINTS
            if name in data.model_fields_set and getattr(data, name) != getattr(client, name)
        ]
        for name in moving:
            _check_url(getattr(data, name))
        details: dict[str, Any] = {}
        if moving:  # while the client still names the old endpoints (revocation)
            keep = data.keep_shared_connectors
            gone = await disconnect_client(self.session, client, keep_shared=keep)
            details["moved"] = {
                "personal_connectors_disconnected": gone.personal,
                "shared_connectors_disconnected": gone.shared,
            }
            if gone.space:
                details["moved"]["space_connectors_disconnected"] = gone.space
        changed: set[str] = set()
        for name in data.model_fields_set & set(_FIELDS):
            value = getattr(data, name)
            if name in URL_FIELDS:
                _check_url(value)
            if getattr(client, name) != value:
                setattr(client, name, value)
                changed.add(name)
        _check_issuer(client)
        if "client_secret" in data.model_fields_set:
            client.client_secret_ref = _secret_ref(data.client_secret)
            changed.add("client_secret")
            details["secret"] = _kind(client.client_secret_ref)
        client.version += 1
        await self.session.flush()
        await self._audit(
            actor, "oauth_client.updated", client, {"fields": sorted(changed), **details}
        )
        return client

    async def delete(self, actor: Actor, client_id: uuid.UUID, version: int) -> None:
        repo = await self._repo(actor)
        client = _found(await repo.get(client_id, lock=True))
        if client.version != version:
            raise Conflict(
                code="oauth_client.version_conflict",
                details={"current_version": client.version},
            )
        uses = await repo.uses(client.id)
        if uses:  # a count only (review M10b-C-4): the people disconnect them
            raise Conflict(code="oauth_client.in_use", details={"accounts": uses})
        await repo.delete(client)
        await self._audit(actor, "oauth_client.deleted", client, {"name": client.name})

    async def _audit(
        self, actor: Actor, action: str, client: OAuthClient, details: dict[str, Any]
    ) -> None:
        await record(self.session, actor, action, "oauth_client", client.id, details)


def _found(client: OAuthClient | None) -> OAuthClient:
    if client is None:
        raise client_not_found()
    return client


def _check_issuer(client: OAuthClient) -> None:
    """A server said to send `iss` always (J13) is checked against a known issuer."""
    if client.issuer_in_response and client.issuer is None:
        raise ValidationFailed(code="oauth_client.issuer_required")


def _check_url(url: str | None) -> None:
    if url is None:
        return
    try:
        egress.check_base_url(url, egress_for(url)[0])
    except egress.EgressBlocked as blocked:
        details = {"reason": blocked.reason}
        raise ValidationFailed(code="oauth_client.url_not_allowed", details=details) from None


def _secret_ref(secret: SecretIn | None) -> str | None:
    if secret is None:
        return None
    if secret.env is not None:
        return secrets.env_ref(secret.env)
    assert secret.value is not None
    return secrets.encrypt(secret.value.get_secret_value())


def _kind(ref: str | None) -> str | None:
    return secrets.kind_of(ref).value if ref is not None else None
