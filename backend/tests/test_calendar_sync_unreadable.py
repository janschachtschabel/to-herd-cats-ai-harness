"""An access that cannot be decrypted (review R21-5): after a restore without the old
`HERD_SECRET_KEY` (or a key changed without `HERD_SECRET_KEY_PREVIOUS`) the stored
password or token of a linked account is unreadable under the key the installation
has. Trying again never helps, so the account turns `needs_reconnect` with
`calendar_sync.credential_unreadable` and its person is told: the activity names the
state and code, and the accounts page offers to connect again (Google) or a new app
password (CalDAV). Without any key the round keeps failing with
`calendar_sync.secret_key_missing` (`test_calendar_sync_identity.py`): the operators
set the key, and the stored accesses read again."""

import uuid

import pytest
from pydantic import SecretStr
from sqlalchemy import select

from app.core.config import get_settings
from app.core.pagination import PageParams
from app.modules.calendars.sync.access import CREDENTIAL_UNREADABLE
from app.modules.calendars.sync.local import person
from app.modules.calendars.sync.models import AccountState
from app.modules.calendars.sync.standing import access_restored
from app.modules.messaging.activity import ActivityService
from app.modules.messaging.notification_models import Notification, NotificationReason
from tests.factories_calendar_sync import account_of, clock, draft, fake, linked, masters, sync
from tests.real_db import RealDb
from tests.support.clock import SettableClock
from tests.support.fake_calendar_provider import FakeCalendarProvider

__all__ = ["clock", "fake"]


async def _told(real_db: RealDb, user_id: uuid.UUID) -> list[Notification]:
    async with real_db.database.session_factory() as session:
        found = await session.scalars(
            select(Notification).where(
                Notification.user_id == user_id,
                Notification.reason == NotificationReason.CALENDAR_SYNC,
            )
        )
        return list(found.all())


async def test_an_access_unreadable_under_a_new_key_needs_a_new_connection(
    real_db: RealDb,
    fake: FakeCalendarProvider,
    clock: SettableClock,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    at = await linked(real_db, fake, clock)
    assert (await sync(real_db, fake, at, clock)).outcome == "synced"
    monkeypatch.setattr(get_settings(), "secret_key", SecretStr("n" * 48))  # restored
    monkeypatch.setattr(get_settings(), "secret_key_previous", None)  # without the old key
    fake.add(at.remote, draft("Nicht gelesen"))

    assert (await sync(real_db, fake, at, clock)).outcome == "needs_reconnect"
    account = await account_of(real_db, at.account_id)
    assert (account.state, account.last_code) == (
        AccountState.NEEDS_RECONNECT,
        CREDENTIAL_UNREADABLE,
    )
    assert await masters(real_db, at.calendar_id) == []  # nothing read without the access
    [told] = await _told(real_db, at.user_id)
    assert told.calendar_account_id == at.account_id
    async with real_db.database.session_factory() as session:
        actor = await person(session, at.user_id)
        page = await ActivityService(session).list(actor, PageParams(), only_open=False)
    [entry] = [e for e in page.items if e.notification.reason == NotificationReason.CALENDAR_SYNC]
    shown = entry.calendar_account
    assert shown is not None
    assert (shown.provider, shown.state, shown.last_code) == (
        "caldav",
        "needs_reconnect",
        CREDENTIAL_UNREADABLE,
    )
    # No longer claimed: a round of the loop would not take it.
    assert account.state not in (AccountState.ACTIVE, AccountState.FAILING)


async def test_a_new_access_under_the_new_key_syncs_again(
    real_db: RealDb,
    fake: FakeCalendarProvider,
    clock: SettableClock,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Connecting again (a new app password, Google's consent) stores the access under
    the key the installation has and resumes the account (`standing.access_restored`)."""
    from app.core import secrets  # noqa: PLC0415
    from app.modules.connectors.models import Connector  # noqa: PLC0415

    at = await linked(real_db, fake, clock)
    monkeypatch.setattr(get_settings(), "secret_key", SecretStr("n" * 48))
    monkeypatch.setattr(get_settings(), "secret_key_previous", None)
    assert (await sync(real_db, fake, at, clock)).outcome == "needs_reconnect"
    account = await account_of(real_db, at.account_id)
    async with real_db.database.session_factory() as session, session.begin():
        connector = await session.get(Connector, account.connector_id)
        assert connector is not None
        connector.secret_ref = secrets.encrypt("YW5uYTpuZXU=")  # her new app password
        await access_restored(session, account.org_id, account.connector_id, clock.now())
    fake.add(at.remote, draft("Wieder da"))
    assert (await sync(real_db, fake, at, clock)).outcome == "synced"
    assert [e.title for e in await masters(real_db, at.calendar_id)] == ["Wieder da"]
