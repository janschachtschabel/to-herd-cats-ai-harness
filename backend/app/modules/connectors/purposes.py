"""What a connector or an OAuth client is for (plan M10 decision 18, task 13a).

- `mcp`: everything of M8. Shared connectors and OAuth apps are managed with
  `ai.manage`, personal connectors with `ai.use`; without the right the AI
  administration answers 404 `ai.not_found`. The M8 services (`connectors/service.py`,
  `oauth/clients.py`, `mcp_servers`) see `mcp` rows alone: a row of another purpose
  answers there like an unknown id and is in no list.
- `calendar`: a person's access to her external calendar. It belongs to her
  (personal, never shared, no MCP server) and needs `calendar.sync`, not `ai.use`: the
  calendar works without AI (goal 1 of the spec). The Google app is managed with
  `calendar.manage`. Without the right: 403 `auth.permission_denied`, as everywhere in
  the calendar.

A connector is used only for its purpose (`credentials.headers_for` refuses the
other, `WrongPurpose`), and connects through an app of its own purpose (a foreign key
in the database). The OAuth callback is each app's own (`oauth/callbacks.py`); the
connector's purpose decides which right the callback checks again and where the
browser goes afterwards (`Rule.return_to`). Extra parameters of the authorization
request come from the purpose (`Rule.extra_authorization`), never from a column.

`create_personal` is how the calendar (task 13c) stores a person's access: the secret
`enc:` only, a generated name (`calendar:<id>`, never typed by anyone: connector names
are unique per owner across purposes, so a typed one could collide with an MCP one),
the origin it was given for in the audit entry, never the secret.

- `drive`, `mail` (plan M11 decisions 4 to 6): Google Drive and mailbox accesses, of a
  person (`create_personal`, with `drive.connect` resp. `mail.connect`) or of a team or
  open space (`create_for_space`: that right and `drive.moderate` resp.
  `mail.moderate` in the space, `Rule.space_use`; never a personal space). Both
  purposes' apps are managed with `drive.manage` resp. `mail.manage`, 403 without.
  `mail` also takes a `password` (an IMAP/SMTP account's, `enc:` only); its origin is
  spelled by the mail module (`imaps://host:port`), recorded as given. The OAuth
  callback of a space's connector checks the space's right again (`oauth/flow.py`)."""

import uuid
from urllib.parse import urlsplit

from pydantic import SecretStr
from sqlalchemy.ext.asyncio import AsyncSession
from uuid_utils.compat import uuid7

from app.core import secrets
from app.core.access import Action, Actor, require
from app.core.errors import Forbidden, ValidationFailed
from app.core.principal import PrincipalType
from app.modules.ai.access import require_ai
from app.modules.audit.recorder import record
from app.modules.connectors.models import (
    SPACE_PURPOSES,
    AuthKind,
    Connector,
    ConnectorScope,
    Purpose,
)
from app.modules.connectors.origins import InvalidOrigin, origin_of
from app.modules.connectors.repository import ConnectorRepository, personal_of, space_of
from app.modules.connectors.rules import KINDS, Rule, rule_for
from app.modules.connectors.schemas import check_auth, check_header
from app.modules.oauth.repository import ClientRepository
from app.modules.spaces.models import SpaceKind
from app.modules.spaces.repository import SpaceRepository

__all__ = [
    "Purpose",
    "Rule",
    "create_for_space",
    "create_personal",
    "personal_repository",
    "require_right",
    "rule_for",
    "space_repository",
]

_MAX_ORIGIN_CHARS = 300


async def require_right(
    session: AsyncSession, actor: Actor, purpose: Purpose, action: Action
) -> None:
    """`mcp`: hidden without the right (404 `ai.not_found`); every other purpose: 403."""
    if purpose == Purpose.MCP:
        await require_ai(session, actor, action)
    else:
        await require(session, actor, action)


async def personal_repository(
    session: AsyncSession, actor: Actor, purpose: Purpose
) -> ConnectorRepository:
    """The acting person's own connectors of `purpose` (never `mcp`), after checking
    `rule.use`."""
    _not_mcp(purpose)
    await _require_use(session, actor, purpose)
    return personal_of(session, actor.org_id, actor.principal.id, purpose)


async def space_repository(
    session: AsyncSession, actor: Actor, purpose: Purpose, space_id: uuid.UUID
) -> ConnectorRepository:
    """The space's connectors of `purpose` (`drive`, `mail`), after checking the acting
    person's `rule.use` and `rule.space_use` in the space as it is now (a space she may
    not read: 404 `space.not_found`; the right missing: 403; an admin without a
    membership: audited, `access.require`)."""
    rule = rule_for(purpose)
    if rule.space_use is None:
        raise ValueError("no space owns a connector of this purpose")
    await _require_use(session, actor, purpose)
    await require(session, actor, rule.space_use, space_id)
    return space_of(session, actor.org_id, space_id, purpose)


async def _require_use(session: AsyncSession, actor: Actor, purpose: Purpose) -> None:
    if actor.principal.type != PrincipalType.USER:
        raise Forbidden(code="auth.permission_denied")
    await require_right(session, actor, purpose, rule_for(purpose).use)


def bare_origin(origin: str, *, plain_http: bool = False) -> str:
    """The origin as `origins.origin_of` spells it (the one `moving` compares); 422
    `connector.origin_invalid` for anything else, a path, query or fragment included.
    `plain_http`: an `http` origin too (a listed CalDAV server, judged by the caller)."""
    try:
        parts = urlsplit(origin)
        bare = not (parts.path or parts.query or parts.fragment or "?" in origin or "#" in origin)
        if bare:
            return origin_of(origin, plain_http=plain_http)
    except (ValueError, InvalidOrigin):
        pass
    raise ValidationFailed(code="connector.origin_invalid")


def _not_mcp(purpose: Purpose) -> None:
    """An MCP connector is made and reached through `ConnectorService` (its names and
    `ai.use`'s 404); asking this module for one is a programming error."""
    if purpose == Purpose.MCP:
        raise ValueError("purposes serves calendar, drive and mail connectors, not mcp ones")


def _origin(kind: AuthKind, origin: str, plain_http: bool) -> str:
    """`bare_origin`'s spelling; a password's origin as the mail module spelled it
    (`scheme://host:port`, printable, at most 300 characters)."""
    if kind != AuthKind.PASSWORD:
        return bare_origin(origin, plain_http=plain_http)
    plain = origin.isprintable() and not any(c.isspace() for c in origin)
    if not plain or "://" not in origin or len(origin) > _MAX_ORIGIN_CHARS:
        raise ValidationFailed(code="connector.origin_invalid")
    return origin


def _check_given(
    purpose: Purpose,
    kind: AuthKind,
    secret: SecretStr | None,
    header_name: str | None,
    oauth_client_id: uuid.UUID | None,
) -> None:
    if kind not in KINDS[purpose]:
        raise ValidationFailed(code="connector.auth_kind_invalid")
    try:
        check_auth(kind, header_name)
        check_header(header_name)
    except ValueError:
        raise ValidationFailed(code="connector.header_name_invalid") from None
    if (kind == AuthKind.OAUTH) != (oauth_client_id is not None) or (
        (kind == AuthKind.OAUTH) == (secret is not None)
    ):
        raise ValidationFailed(code="connector.secret_invalid")
    if secret is not None and not secret.get_secret_value().strip():
        raise ValidationFailed(code="connector.secret_invalid")  # never the database's check


async def _check_client(
    session: AsyncSession, actor: Actor, purpose: Purpose, oauth_client_id: uuid.UUID | None
) -> None:
    if oauth_client_id is not None:
        clients = ClientRepository(session, actor.org_id, purpose)
        if await clients.get_shared_lock(oauth_client_id) is None:
            raise ValidationFailed(code="connector.oauth_client_invalid")


async def create_personal(
    session: AsyncSession,
    actor: Actor,
    *,
    purpose: Purpose,
    kind: AuthKind,
    origin: str,
    secret: SecretStr | None = None,
    header_name: str | None = None,
    oauth_client_id: uuid.UUID | None = None,
    plain_http: bool = False,
) -> Connector:
    """The acting person's new connector of `purpose` (never `mcp`; checks `rule.use`).
    `bearer`, `header` and `password` (mail only) take the secret (stored `enc:`; empty
    or blank: 422 `connector.secret_invalid`; a kind the purpose does not store: 422
    `connector.auth_kind_invalid`); `oauth` names an app of the same purpose and gets its
    tokens through the flow (`oauth/flow.py`). `origin` is recorded as `bare_origin`
    spells it (`plain_http`: a listed CalDAV server's `http` origin, task 15)."""
    repo = await personal_repository(session, actor, purpose)
    _check_given(purpose, kind, secret, header_name, oauth_client_id)
    where = _origin(kind, origin, plain_http)
    await _check_client(session, actor, purpose, oauth_client_id)
    return await _store(
        session,
        actor,
        repo,
        ConnectorScope.PERSONAL,
        purpose,
        kind,
        where,
        secret=secret,
        header_name=header_name,
        oauth_client_id=oauth_client_id,
    )


async def create_for_space(
    session: AsyncSession,
    actor: Actor,
    *,
    purpose: Purpose,
    space_id: uuid.UUID,
    kind: AuthKind,
    origin: str,
    secret: SecretStr | None = None,
    oauth_client_id: uuid.UUID | None = None,
) -> Connector:
    """A team or open space's new connector of `purpose` (`drive`, `mail`; checks the
    acting person's `rule.use` and `rule.space_use` in the space; a personal space: 422
    `connector.space_invalid`). `oauth` names an app of the purpose; `password` (mail)
    takes the secret, stored `enc:` only (no key: 422 `secrets.key_missing`)."""
    if purpose not in SPACE_PURPOSES:
        raise ValueError("no space owns a connector of this purpose")
    repo = await space_repository(session, actor, purpose, space_id)
    space = await SpaceRepository(session).get(actor.org_id, space_id)
    if space is None or space.kind == SpaceKind.PERSONAL:
        raise ValidationFailed(code="connector.space_invalid")
    _check_given(purpose, kind, secret, None, oauth_client_id)
    where = _origin(kind, origin, False)
    await _check_client(session, actor, purpose, oauth_client_id)
    return await _store(
        session,
        actor,
        repo,
        ConnectorScope.SPACE,
        purpose,
        kind,
        where,
        secret=secret,
        oauth_client_id=oauth_client_id,
    )


async def _store(
    session: AsyncSession,
    actor: Actor,
    repo: ConnectorRepository,
    scope: ConnectorScope,
    purpose: Purpose,
    kind: AuthKind,
    where: str,
    *,
    secret: SecretStr | None,
    header_name: str | None = None,
    oauth_client_id: uuid.UUID | None = None,
) -> Connector:
    connector_id = uuid7()
    connector = await repo.create(
        connector_id=connector_id,
        scope=scope,
        name=f"{purpose.value}:{connector_id}",
        auth_kind=kind,
        header_name=header_name,
        secret_ref=secrets.encrypt(secret.get_secret_value()) if secret is not None else None,
        oauth_client_id=oauth_client_id,
    )
    details: dict[str, object] = {
        "scope": scope.value,
        "purpose": purpose.value,
        "auth_kind": kind.value,
        "origin": where,
        "secret": "enc" if secret is not None else None,
    }
    if repo.space_id is not None:
        details["space_id"] = str(repo.space_id)
    await record(session, actor, "connector.created", "connector", connector.id, details)
    return connector
