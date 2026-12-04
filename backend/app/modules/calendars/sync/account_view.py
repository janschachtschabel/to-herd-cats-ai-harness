"""Accounts as the API answers them: each with the name of the calendar app it
connects through (`AccountOut.app_name`, null for CalDAV), read in one statement for
all (review R17-10: two Google accounts are told apart by their app)."""

from collections.abc import Sequence

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.access import Actor
from app.modules.calendars.sync.account_app_repository import AccountAppRepository
from app.modules.calendars.sync.models import CalendarAccount
from app.modules.calendars.sync.schemas import AccountOut


async def accounts_out(
    session: AsyncSession, actor: Actor, rows: Sequence[CalendarAccount]
) -> list[AccountOut]:
    names = await AccountAppRepository(session, actor.org_id).names(
        {row.connector_id for row in rows}
    )
    return [AccountOut.of(row, names.get(row.connector_id)) for row in rows]


async def account_out(session: AsyncSession, actor: Actor, row: CalendarAccount) -> AccountOut:
    (out,) = await accounts_out(session, actor, [row])
    return out
