"""The calendar apps a person may connect a Google account through (plan M10 task 17):
the organisation's OAuth clients of purpose `calendar`, by id and name only, for
whoever holds `calendar.sync` (403 otherwise, as everywhere in the calendar). Their
endpoints, client id and secret stay with the administration (`admin_router.py`)."""

import uuid
from dataclasses import dataclass

from sqlalchemy.ext.asyncio import AsyncSession

from app.core import pagination
from app.core.access import Action, Actor, require
from app.core.pagination import PageParams, decode_id_cursor
from app.modules.calendars.sync.accounts import person_only
from app.modules.connectors.models import Purpose
from app.modules.oauth.repository import ClientRepository


@dataclass(frozen=True, slots=True)
class CalendarApp:
    id: uuid.UUID
    name: str


async def list_apps(
    session: AsyncSession, actor: Actor, params: PageParams
) -> pagination.Page[CalendarApp]:
    after = decode_id_cursor(params.cursor) if params.cursor else None  # 422 before 403
    person_only(actor)
    await require(session, actor, Action.CALENDAR_SYNC)
    rows = await ClientRepository(session, actor.org_id, Purpose.CALENDAR).page(
        after, params.limit + 1
    )
    apps = [CalendarApp(row.id, row.name) for row in rows]
    return pagination.id_page(apps, params.limit, lambda app: app.id)
