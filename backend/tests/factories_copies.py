"""Mirror copies for tests (plan M10 task 16), on the real database against the Google
stub: more people, a Google account per person (its own remote calendar, its link the
copy target unless said), local calendars and events with attendees, answers, and the
copies the stub holds."""

import uuid
from datetime import UTC, datetime, timedelta

from sqlalchemy import select

from app.core import secrets
from app.core.principal import SystemRole
from app.modules.calendars.attendee_lists import Invitee, Kind
from app.modules.calendars.attendee_models import Response
from app.modules.calendars.event_models import CalendarEvent
from app.modules.calendars.event_times import Times
from app.modules.calendars.events import EventService, NewEvent
from app.modules.calendars.invitations import InvitationService
from app.modules.calendars.models import Calendar, CalendarColor, CalendarKind
from app.modules.calendars.sync.engine import Result, sync_account
from app.modules.calendars.sync.local import person
from app.modules.calendars.sync.models import CalendarAccount, CalendarLink, LinkMode, Provider
from app.modules.oauth.models import OAuthClient
from app.modules.spaces.models import Space, SpaceKind
from app.modules.spaces.service import SpaceService
from app.modules.users.models import User
from tests.factories_calendar_sync import Linked, drain, switch
from tests.factories_google import provider_for
from tests.factories_purposes import calendar_client, calendar_connector
from tests.real_db import RealDb
from tests.support.clock import SettableClock
from tests.support.google_calendar_stub import GoogleStub
from tests.support.oauth_stub import Grant, OAuthStub

SERIES = Times(
    starts_at=datetime(2026, 11, 24, 9, 0, tzinfo=UTC),
    ends_at=datetime(2026, 11, 24, 10, 0, tzinfo=UTC),
    tzid="Europe/Berlin",
    rrule="FREQ=WEEKLY;COUNT=4",
)
SINGLE = Times(
    starts_at=datetime(2026, 11, 25, 13, 0, tzinfo=UTC),
    ends_at=datetime(2026, 11, 25, 14, 0, tzinfo=UTC),
    tzid="Europe/Berlin",
)


async def user_id(real_db: RealDb, email: str) -> uuid.UUID:
    async with real_db.database.session_factory() as session:
        found = await session.scalar(select(User.id).where(User.email == email))
        assert found is not None
        return found


async def new_person(real_db: RealDb, name: str) -> uuid.UUID:
    """A member with her personal space, committed."""
    async with real_db.database.session_factory() as session, session.begin():
        made = User(
            org_id=real_db.org_id,
            email=f"{name}@real.example.com",
            name=name,
            password_hash="!",
            system_role=SystemRole.MEMBER,
        )
        session.add(made)
        await session.flush()
        await SpaceService(session).create_personal(made)
        return made.id


async def google_for(
    real_db: RealDb,
    stub: GoogleStub,
    oauth: OAuthStub,
    clock: SettableClock,
    who: uuid.UUID,
    cal: str,
    *,
    target: bool = True,
    mode: LinkMode = LinkMode.TWO_WAY,
) -> Linked:
    """Her Google account (renewable at the OAuth stub), an `external` calendar of her
    personal space linked to `cal` at the stub, and (`target`) that link as the
    account's copy target."""
    await switch(real_db, True)
    stub.state.calendar(cal, cal)
    refresh = f"1//refresh-{cal}"
    oauth.state.refresh[refresh] = Grant(oauth.state.client_id, "", "", "calendar", None)
    async with real_db.database.session_factory() as session, session.begin():
        user = await session.get(User, who)
        owner = await session.scalar(select(User).where(User.email == real_db.owner_email))
        assert user is not None and owner is not None
        client = await session.scalar(select(OAuthClient).where(OAuthClient.name == "Google"))
        if client is None:
            client = await calendar_client(session, owner, oauth)
        connector = await calendar_connector(session, user, client)
        connector.secret_ref = secrets.encrypt(f"ya29.token-{cal}")
        connector.refresh_token_ref = secrets.encrypt(refresh)
        connector.token_expires_at = datetime.now(UTC) + timedelta(hours=1)
        space = await _personal(session, user.id)
        account = CalendarAccount(
            org_id=user.org_id,
            user_id=user.id,
            provider=Provider.GOOGLE,
            connector_id=connector.id,
            origins=[stub.origin],
            next_sync_at=clock.now(),
            version=1,
        )
        calendar = Calendar(
            org_id=user.org_id,
            space_id=space,
            name=cal,
            color=CalendarColor.TEAL,
            kind=CalendarKind.EXTERNAL,
            time_zone="Europe/Berlin",
            version=1,
        )
        session.add_all([account, calendar])
        await session.flush()
        link = CalendarLink(
            org_id=user.org_id,
            account_id=account.id,
            calendar_id=calendar.id,
            space_id=space,
            remote_id=cal,
            mode=mode,
            version=1,
        )
        session.add(link)
        await session.flush()
        if target:
            account.copy_link_id = link.id
        return Linked(user.org_id, user.id, account.id, link.id, calendar.id, space, cal)


async def _personal(session: object, who: uuid.UUID) -> uuid.UUID:
    found = await session.scalar(  # type: ignore[attr-defined]
        select(Space.id).where(Space.kind == SpaceKind.PERSONAL, Space.owner_user_id == who)
    )
    assert found is not None
    return uuid.UUID(str(found))


async def local_calendar(real_db: RealDb, who: uuid.UUID, name: str = "Mein Kalender") -> uuid.UUID:
    async with real_db.database.session_factory() as session, session.begin():
        made = Calendar(
            org_id=real_db.org_id,
            space_id=await _personal(session, who),
            name=name,
            color=CalendarColor.BLUE,
            kind=CalendarKind.LOCAL,
            time_zone="Europe/Berlin",
            version=1,
        )
        session.add(made)
        await session.flush()
        return made.id


async def make_event(
    real_db: RealDb,
    calendar_id: uuid.UUID,
    organiser: uuid.UUID,
    title: str,
    when: Times = SERIES,
    **content: object,
) -> uuid.UUID:
    async with real_db.database.session_factory() as session, session.begin():
        actor = await person(session, organiser)
        made = await EventService(session).create(
            actor,
            calendar_id,
            NewEvent(title, when, **content),  # type: ignore[arg-type]
        )
        made_id = made.id
    await drain(real_db)
    return made_id


async def invite(
    real_db: RealDb, event_id: uuid.UUID, people: list[uuid.UUID], emails: tuple[str, ...] = ()
) -> None:
    """The organiser sets the event row's attendees: these people and addresses."""
    async with real_db.database.session_factory() as session, session.begin():
        event = await session.get(CalendarEvent, event_id)
        assert event is not None
        actor = await person(session, event.organizer_id)
        wanted = [Invitee(Kind.USER, id=p) for p in people]
        wanted += [Invitee(Kind.EMAIL, email=e) for e in emails]
        await InvitationService(session).set_attendees(
            actor, event_id, wanted, version=event.version
        )
    await drain(real_db)


async def answer(real_db: RealDb, event_id: uuid.UUID, who: uuid.UUID, response: Response) -> None:
    async with real_db.database.session_factory() as session, session.begin():
        event = await session.get(CalendarEvent, event_id)
        assert event is not None
        await InvitationService(session).respond(
            await person(session, who), event_id, response, version=event.version
        )
    await drain(real_db)


async def response_of(real_db: RealDb, event_id: uuid.UUID, who: uuid.UUID) -> str | None:
    from app.modules.calendars.attendee_models import CalendarEventAttendee  # noqa: PLC0415

    async with real_db.database.session_factory() as session:
        found = await session.scalar(
            select(CalendarEventAttendee.response).where(
                CalendarEventAttendee.event_id == event_id,
                CalendarEventAttendee.principal_id == who,
            )
        )
        return None if found is None else str(found)


async def synced(real_db: RealDb, stub: GoogleStub, at: Linked, clock: SettableClock) -> Result:
    return await sync_account(real_db.database, at.account_id, provider_for(stub), clock)


def live(stub: GoogleStub, cal: str) -> dict[str, dict[str, object]]:
    """The live events (masters, singles and exceptions) the stub holds in `cal`."""
    held = stub.state.calendars[cal].events
    return {k: v for k, v in held.items() if v.get("status") != "cancelled"}


def masters_in(stub: GoogleStub, cal: str) -> dict[str, dict[str, object]]:
    return {k: v for k, v in live(stub, cal).items() if "recurringEventId" not in v}
