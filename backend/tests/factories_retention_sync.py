"""Rows of the sync tables for the retention test (`test_retention_upkeep.py`): a sync
conflict kept, a copy's remote object kept to delete (plan M10 task 16, review
R16-1), and an agent's event proposal expiring (task 19), each at a given moment."""

import uuid
from datetime import datetime, timedelta

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.models_base import Base
from app.modules.agents.models import Agent, AgentKind, AgentStatus
from app.modules.calendars.models import Calendar, CalendarColor
from app.modules.calendars.proposal_models import CalendarEventProposal
from app.modules.calendars.sync.conflict_models import CalendarSyncConflict
from app.modules.calendars.sync.models import CalendarAccount, Provider
from app.modules.calendars.sync.remote_deletion_models import CalendarRemoteDeletion
from app.modules.connectors.models import AuthKind, Connector, ConnectorScope, Purpose
from app.modules.orgs.models import Organization
from app.modules.spaces.models import Space
from app.modules.spaces.service import SpaceService
from app.modules.users.models import User


async def _account(
    session: AsyncSession, org: Organization, user: User, at: datetime
) -> CalendarAccount:
    connector = Connector(
        org_id=org.id,
        scope=ConnectorScope.PERSONAL,
        owner_id=user.id,
        name=f"calendar:{uuid.uuid4()}",
        auth_kind=AuthKind.HEADER,
        header_name="Authorization",
        secret_ref="enc:test",
        purpose=Purpose.CALENDAR,
    )
    session.add(connector)
    await session.flush()
    account = CalendarAccount(
        org_id=org.id,
        user_id=user.id,
        provider=Provider.CALDAV,
        connector_id=connector.id,
        origins=["https://caldav.example.com"],
        next_sync_at=at,
    )
    session.add(account)
    await session.flush()
    return account


async def conflict(session: AsyncSession, org: Organization, user: User, at: datetime) -> Base:
    """A linked calendar's sync conflict kept at `at`."""
    account = await _account(session, org, user, at)
    return CalendarSyncConflict(
        org_id=org.id,
        user_id=user.id,
        account_id=account.id,
        remote_deleted=False,
        kept={},
        created_at=at,
    )


async def remote_deletion(
    session: AsyncSession, org: Organization, user: User, at: datetime
) -> Base:
    """A copy's remote object kept to delete at `at`."""
    account = await _account(session, org, user, at)
    return CalendarRemoteDeletion(
        org_id=org.id,
        account_id=account.id,
        calendar_remote_id="https://caldav.example.com/cal/",
        remote_id=f"copy-{uuid.uuid4().hex}",
        etag='"1"',
        created_at=at,
    )


async def proposal(session: AsyncSession, org: Organization, user: User, at: datetime) -> Base:
    """An agent's event proposal that expired at `at`."""
    space = await session.scalar(select(Space).where(Space.owner_user_id == user.id))
    if space is None:
        space = await SpaceService(session).create_personal(user)
    calendar = Calendar(org_id=org.id, space_id=space.id, name="K", color=CalendarColor.BLUE)
    agent = Agent(
        org_id=org.id,
        name=f"Ava {uuid.uuid4()}",
        kind=AgentKind.EXTERNAL,  # no connection needed; the proposal only names it
        responsible_user_id=user.id,
        status=AgentStatus.ACTIVE,
    )
    session.add_all([calendar, agent])
    await session.flush()
    return CalendarEventProposal(
        org_id=org.id,
        user_id=user.id,
        agent_id=agent.id,
        run_id=uuid.uuid4(),
        calendar_id=calendar.id,
        title="T",
        all_day=False,
        starts_at=at,
        ends_at=at,
        tzid="UTC",
        visibility="default",
        busy=True,
        copy_out=True,
        created_at=at - timedelta(days=14),
        expires_at=at,
    )
