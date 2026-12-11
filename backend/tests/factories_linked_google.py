"""A two-way (or `mode`) linked Google calendar of Alice's in the test's session (plan
M10 task 19: `invite_external`, linked calendars as the location `external`): her
account, the `external` calendar of her personal space, its link, and an event of hers
there already sent to the provider."""

import uuid
from datetime import UTC, datetime

import pytest
from pydantic import SecretStr
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.modules.calendars.models import Calendar, CalendarColor, CalendarKind
from app.modules.calendars.sync.models import (
    CalendarAccount,
    CalendarEventLink,
    CalendarLink,
    EventLinkState,
    LinkMode,
    Provider,
)
from app.modules.users.models import User
from tests.factories_agents import Bench
from tests.factories_calendar import new_event
from tests.factories_purposes import calendar_connector, sync_on
from tests.factories_spaces import personal_space_of


async def linked(session: AsyncSession, user: User, mode: LinkMode = LinkMode.TWO_WAY) -> Calendar:
    """Her Google account and an `external` calendar of her personal space linked to a
    remote one (`mode`)."""
    connector = await calendar_connector(session, user)
    account = CalendarAccount(
        org_id=user.org_id,
        user_id=user.id,
        provider=Provider.GOOGLE,
        connector_id=connector.id,
        origins=["https://www.googleapis.com"],
        next_sync_at=datetime.now(UTC),
        version=1,
    )
    space = await personal_space_of(session, user)
    calendar = Calendar(
        org_id=user.org_id,
        space_id=space.id,
        name="Google",
        color=CalendarColor.TEAL,
        kind=CalendarKind.EXTERNAL,
        time_zone="Europe/Berlin",
        version=1,
    )
    session.add_all([account, calendar])
    await session.flush()
    session.add(
        CalendarLink(
            org_id=user.org_id,
            account_id=account.id,
            calendar_id=calendar.id,
            space_id=space.id,
            remote_id="primary",
            mode=mode,
            version=1,
        )
    )
    await session.flush()
    return calendar


async def sent(session: AsyncSession, calendar: Calendar, event_id: str) -> None:
    """The event was sent to the provider (its link `synced`)."""
    link = await link_of(session, calendar)
    event = uuid.UUID(event_id)
    session.add(
        CalendarEventLink(
            org_id=calendar.org_id,
            link_id=link.id,
            event_id=event,
            remote_id=CalendarEventLink.remote_id_for(event, 0),
            state=EventLinkState.SYNCED,
            version=1,
        )
    )
    await session.flush()


async def link_of(session: AsyncSession, calendar: Calendar) -> CalendarLink:
    found = await session.scalar(
        select(CalendarLink).where(CalendarLink.calendar_id == calendar.id)
    )
    assert found is not None
    return found


async def google_event(bench: Bench, mode: LinkMode = LinkMode.TWO_WAY) -> tuple[Calendar, str]:
    alice = bench.people.users["alice"]
    await sync_on(bench.people.admin)
    with pytest.MonkeyPatch.context() as patch:  # its connector's secret is stored `enc:`
        patch.setattr(get_settings(), "secret_key", SecretStr("s" * 48))
        calendar = await linked(bench.session, alice, mode)
    made = await new_event(bench.people.alice, calendar.id, title="Abendessen")
    await sent(bench.session, calendar, made["id"])
    return calendar, made["id"]
