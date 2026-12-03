"""Whether a provider tells an event's outside addresses (plan M10 task 16, decision 7;
`attendee_lists.Delivery`): the event's calendar has a `two_way` link of a
Google account (`sendUpdates=all`), read (`ok`), in the account's person's own personal
space (a round sends no other), the account `active` (one paused, failing or waiting
for a new consent sends nothing) and the event sent and confirmed there (its event
link `synced`; one not yet sent, or refused, has told nobody: review R16-11). Such a
link with the event not yet confirmed is `pending` (review M10b-C-2: Google tells the
addresses with the next round, which then announces the event so a reader looks
again, `push._sent`)."""

import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.calendars.attendee_lists import Delivery
from app.modules.calendars.event_models import CalendarEvent
from app.modules.calendars.models import Calendar
from app.modules.calendars.sync.models import (
    AccountState,
    CalendarAccount,
    CalendarEventLink,
    CalendarLink,
    EventLinkState,
    LinkMode,
    LinkStatus,
    Provider,
)
from app.modules.calendars.sync.repository import LINKABLE_KINDS
from app.modules.spaces.models import Space, SpaceKind


class DeliveryRepository:
    def __init__(self, session: AsyncSession, org_id: uuid.UUID) -> None:
        self.session = session
        self.org_id = org_id

    async def delivery(self, event: CalendarEvent) -> Delivery:
        """How the event row's addresses are told by its calendar's link (an
        override's by its series' event link)."""
        sent = (
            select(CalendarEventLink.state)
            .where(
                CalendarEventLink.link_id == CalendarLink.id,
                CalendarEventLink.event_id == (event.series_id or event.id),
            )
            .scalar_subquery()
        )
        stmt = (
            select(sent)
            .select_from(CalendarLink)
            .join(CalendarAccount, CalendarAccount.id == CalendarLink.account_id)
            .join(Calendar, Calendar.id == CalendarLink.calendar_id)
            .join(Space, Space.id == Calendar.space_id)
            .where(
                CalendarLink.org_id == self.org_id,
                CalendarLink.calendar_id == event.calendar_id,
                CalendarLink.mode == LinkMode.TWO_WAY,
                CalendarLink.state == LinkStatus.OK,
                CalendarAccount.provider == Provider.GOOGLE,
                CalendarAccount.state == AccountState.ACTIVE,
                Calendar.kind.in_(LINKABLE_KINDS),
                Space.kind == SpaceKind.PERSONAL,
                Space.owner_user_id == CalendarAccount.user_id,
            )
            .limit(1)
        )
        found = (await self.session.execute(stmt)).first()
        if found is None:
            return Delivery.NOT_SENT
        return Delivery.PROVIDER if found[0] == EventLinkState.SYNCED else Delivery.PENDING
