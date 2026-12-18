"""The rows of the mail measurement (plan M11 Task 23), written straight into the
measurement's own database: people of the installation's organisation (the one that
signs in) with a password this run knows, the organisation's mail switch on, IMAP
mailboxes on the stubs (each a password connector stored `enc:` as connecting stores
it, `mailboxes.store_password`; the server is not asked, the stubs know the one user)
and team spaces whose mailbox takes mail in (`intake`). Every run's people and spaces
are its own (named with a token of the run)."""

import secrets
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime

from pydantic import SecretStr
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.access import actor_for
from app.core.principal import SystemRole
from app.core.security import hash_password
from app.modules.auth.context import AuthContext
from app.modules.integrations.models import IntegrationSetting
from app.modules.mail.mailboxes import store_password
from app.modules.mail.models import Mailbox, MailboxKind, MailboxState
from app.modules.spaces.models import Space, SpaceKind
from app.modules.spaces.service import SpaceService
from app.modules.users.models import User
from scripts.measure_calendar_people import installation

STUB_USER = "messung@messung.example"
STUB_PASSWORD = secrets.token_urlsafe(16)  # the stubs' only account, this run's
SPACE_MAILBOXES = 3  # mailboxes.MAX_SPACE


@dataclass(frozen=True)
class Endpoint:
    host: str
    port: int


@dataclass
class Person:
    user: User
    email: str
    mailbox_id: uuid.UUID | None = None


async def switch_on(session: AsyncSession, org_id: uuid.UUID) -> None:
    found = await session.get(IntegrationSetting, org_id)
    if found is None:
        session.add(IntegrationSetting(org_id=org_id, mail_enabled=True, version=1))
    else:
        found.mail_enabled = True
    await session.flush()


async def people(
    session: AsyncSession, count: int, password: str, *, admin: bool = False
) -> tuple[uuid.UUID, list[Person]]:
    org = await installation(session)
    await switch_on(session, org.id)
    password_hash, run = hash_password(password), secrets.token_hex(4)
    made = []
    for i in range(count):
        email = f"mail{i:03d}.{run}@messung.example"
        user = User(
            org_id=org.id,
            email=email,
            name=f"Mail {i:03d}",
            password_hash=password_hash,
            system_role=SystemRole.ADMIN if admin else SystemRole.MEMBER,
            is_active=True,
        )
        session.add(user)
        await session.flush()
        await SpaceService(session).create_personal(user)
        made.append(Person(user, email))
    return org.id, made


def _box(
    org_id: uuid.UUID, where: Endpoint, *, owner: uuid.UUID | None, space: uuid.UUID | None
) -> Mailbox:
    return Mailbox(
        org_id=org_id,
        owner_id=owner,
        space_id=space,
        kind=MailboxKind.IMAP.value,
        address=STUB_USER,
        label="Messung",
        username=STUB_USER,
        imap_host=where.host,
        imap_port=where.port,
        imap_security="tls",
        smtp_host=where.host,
        smtp_port=where.port,
        smtp_security="tls",
        file_sent=False,
        state=MailboxState.ACTIVE.value,
    )


async def _stored(session: AsyncSession, user: User, box: Mailbox, where: Endpoint) -> Mailbox:
    actor = await actor_for(session, AuthContext(user=user))
    origin = f"imaps://{where.host}:{where.port}"
    connector = await store_password(session, actor, box, origin, SecretStr(STUB_PASSWORD))
    box.connector_id = connector.id
    session.add(box)
    await session.flush()
    return box


async def personal_mailbox(session: AsyncSession, person: Person, where: Endpoint) -> uuid.UUID:
    box = _box(person.user.org_id, where, owner=person.user.id, space=None)
    person.mailbox_id = (await _stored(session, person.user, box, where)).id
    return person.mailbox_id


async def intake_mailboxes(
    session: AsyncSession, moderator: User, places: list[Endpoint], now: datetime
) -> list[uuid.UUID]:
    """One team mailbox per place, three to a space, their intake on since `now`
    (nothing due yet: `next_poll_at` is set when the worker runs)."""
    actor = await actor_for(session, AuthContext(user=moderator))
    run, made = secrets.token_hex(4), []
    space: Space | None = None
    for i, where in enumerate(places):
        if i % SPACE_MAILBOXES == 0:
            space = await SpaceService(session).create(actor, SpaceKind.TEAM, f"Eingang {run} {i}")
        assert space is not None
        box = _box(moderator.org_id, where, owner=None, space=space.id)
        box.intake, box.intake_since = True, now
        made.append((await _stored(session, moderator, box, where)).id)
    return made


async def stop_earlier_intakes(session: AsyncSession) -> None:
    """Earlier runs' intake mailboxes take no more mail (their stubs are gone)."""
    for box in await session.scalars(select(Mailbox).where(Mailbox.intake)):
        box.intake = False
    await session.flush()


def utc_now() -> datetime:
    return datetime.now(UTC)
