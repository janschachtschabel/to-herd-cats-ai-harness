"""People of the calendar's process measurements (plan M10 Task 23): an organisation of
its own per run (named with the run's moment, so a run never meets an earlier one's
rows), its people (members, active, a random password nobody knows) each with her
personal space, written straight into the measurement's own database. Only the
installation's organisation (the first) signs in (`AuthService._login`, by design), so
a run that signs in takes that one (`signs_in=True`) and keeps apart by its people's
addresses, and a run of its own first makes sure the installation's exists
(`installation`), so it never becomes it: the subcommands run in any order on one
database (review R23-9)."""

import secrets
import uuid
from dataclasses import dataclass
from datetime import datetime

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.principal import SystemRole
from app.core.security import hash_password
from app.modules.calendars.models import Calendar, CalendarColor, CalendarKind
from app.modules.orgs.models import Organization
from app.modules.orgs.repository import OrganizationRepository
from app.modules.spaces.service import SpaceService
from app.modules.users.models import User

ZONE = "Europe/Berlin"


@dataclass
class Person:
    user: User
    space_id: uuid.UUID  # her personal space


INSTALLATION = "Messung (Installation)"


async def installation(session: AsyncSession) -> Organization:
    """The installation's organisation (the first), made when the database has none."""
    found = await OrganizationRepository(session).get_default()
    if found is None:
        found = Organization(name=INSTALLATION)
        session.add(found)
        await session.flush()
    return found


async def organisation(
    session: AsyncSession, purpose: str, count: int, at: datetime, *, signs_in: bool = False
) -> tuple[uuid.UUID, list[Person]]:
    org = await installation(session)
    if not signs_in:
        org = Organization(name=f"Messung {purpose} {at.isoformat(timespec='seconds')}")
        session.add(org)
        await session.flush()
    password_hash = hash_password(secrets.token_urlsafe(16))
    run = secrets.token_hex(6)  # this run's people, whatever organisation they are in
    people = []
    for i in range(count):
        user = User(
            org_id=org.id,
            email=f"person{i:03d}.{run}@messung.example",
            name=f"Person {i:03d}",
            password_hash=password_hash,
            system_role=SystemRole.MEMBER,
            is_active=True,
        )
        session.add(user)
        await session.flush()
        space = await SpaceService(session).create_personal(user)
        people.append(Person(user, space.id))
    return org.id, people


async def calendar_of(
    session: AsyncSession,
    org_id: uuid.UUID,
    space_id: uuid.UUID,
    *,
    kind: CalendarKind = CalendarKind.LOCAL,
    name: str | None = None,
) -> Calendar:
    """A calendar in the space (a default when it has no name and is `local`)."""
    made = Calendar(
        org_id=org_id,
        space_id=space_id,
        name=name,
        color=CalendarColor.BLUE,
        is_default=name is None and kind == CalendarKind.LOCAL,
        kind=kind,
        time_zone=ZONE,
    )
    session.add(made)
    await session.flush()
    return made
