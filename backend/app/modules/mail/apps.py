"""The mail apps (plan M11 task 10, as Drive's `drive/apps.py`): the organisation's
OAuth clients of purpose `mail`, through which Gmail mailboxes connect.

- A Gmail app from the template (`gmail/preset.google_mail`), listed, changed and
  deleted by the administration with `mail.manage` through `ClientService(session,
  Purpose.MAIL)` (audited as every OAuth app; the secret never answered; new endpoints
  leave the mailboxes through it waiting, `connectors/moving.py`).
- `list_apps`: the apps a person may connect through, by id and name only, for
  whoever holds `mail.connect` (403 otherwise)."""

import uuid
from dataclasses import dataclass

from sqlalchemy.ext.asyncio import AsyncSession

from app.core import pagination
from app.core.access import Action, Actor, require
from app.core.pagination import PageParams, decode_id_cursor
from app.modules.connectors.models import Purpose
from app.modules.oauth.repository import ClientRepository


@dataclass(frozen=True, slots=True)
class MailApp:
    id: uuid.UUID
    name: str


async def list_apps(
    session: AsyncSession, actor: Actor, params: PageParams
) -> pagination.Page[MailApp]:
    after = decode_id_cursor(params.cursor) if params.cursor else None  # 422 before 403
    await require(session, actor, Action.MAIL_CONNECT)
    rows = await ClientRepository(session, actor.org_id, Purpose.MAIL).page(after, params.limit + 1)
    apps = [MailApp(row.id, row.name) for row in rows]
    return pagination.id_page(apps, params.limit, lambda app: app.id)
