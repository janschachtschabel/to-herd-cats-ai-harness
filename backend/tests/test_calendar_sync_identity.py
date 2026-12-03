"""The same account after a new consent (plan M10 task 14, 13c review): a provider that
names its account (`provider.KnowsIdentity`) has it compared at the start of every
round with what the account's first round kept, a keyed digest
(`sync/identity.py`: HMAC under `HERD_SECRET_KEY`, never the id or address). Another
account is refused (`calendar_sync.identity_changed`, `needs_reconnect`) before
anything is read; a digest under `HERD_SECRET_KEY_PREVIOUS` still counts and is kept
anew under the current key; one under a key neither current nor previous is learned
anew and audited, and without a key the round fails with
`calendar_sync.secret_key_missing` (review R14-8, R14-12)."""

import hashlib
import uuid

import pytest
from pydantic import SecretStr
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.modules.ai.secret_rotation import rotate_secrets
from app.modules.audit.models import AuditLog
from app.modules.calendars.sync import identity, providers
from app.modules.calendars.sync.models import AccountState, CalendarAccount, Provider
from app.modules.calendars.sync.provider import Access
from app.modules.calendars.sync.standing import access_restored
from tests.factories_calendar_accounts import ACCOUNTS, Syncing, connect, syncing
from tests.factories_calendar_sync import account_of, clock, draft, linked, masters, sync
from tests.real_db import RealDb
from tests.support.clock import SettableClock
from tests.support.fake_calendar_provider import FakeCalendarProvider

__all__ = ["clock", "syncing"]

ANNA = "anna@example.com"
OTHER = "jemand@example.org"


class NamedProvider(FakeCalendarProvider):
    """The provider in memory that names its account, as Google does."""

    def __init__(self) -> None:
        super().__init__()
        self.subject = ANNA

    async def identity(self, access: Access) -> str:
        await self._enter("identity", access)
        try:
            return self.subject
        finally:
            self.in_flight -= 1


@pytest.fixture
def named(monkeypatch: pytest.MonkeyPatch) -> NamedProvider:
    monkeypatch.setattr(get_settings(), "secret_key", SecretStr("s" * 48))
    monkeypatch.setattr(get_settings(), "secret_key_previous", None)
    return NamedProvider()


async def _consent_again(real_db: RealDb, at_account: object, clock: SettableClock) -> None:
    """She consented once more: the connector's waiting accounts sync again."""
    account = await account_of(real_db, at_account)  # type: ignore[arg-type]
    async with real_db.database.session_factory() as session, session.begin():
        await access_restored(session, account.org_id, account.connector_id, clock.now())


async def test_the_first_round_keeps_a_keyed_digest_never_the_id(
    real_db: RealDb, named: NamedProvider, clock: SettableClock
) -> None:
    at = await linked(real_db, named, clock)
    assert (await sync(real_db, named, at, clock)).outcome == "synced"
    assert named.calls[0] == "identity"  # before anything is read
    account = await account_of(real_db, at.account_id)
    kept = account.identity_digest
    assert kept is not None and len(kept) == 32
    assert kept == identity.digest(Provider.CALDAV, ANNA, get_settings().secret_key)
    assert kept != hashlib.sha256(ANNA.encode()).digest()
    assert all(ANNA not in str(v) for v in vars(account).values())


async def test_another_account_after_consent_is_refused_and_nothing_syncs(
    real_db: RealDb, named: NamedProvider, clock: SettableClock
) -> None:
    at = await linked(real_db, named, clock)
    await sync(real_db, named, at, clock)
    kept = (await account_of(real_db, at.account_id)).identity_digest
    named.add(at.remote, draft("Fremdes Konto"))
    named.subject = OTHER
    await _consent_again(real_db, at.account_id, clock)
    result = await sync(real_db, named, at, clock)
    assert result.outcome == "needs_reconnect"
    account = await account_of(real_db, at.account_id)
    assert (account.state, account.last_code) == (
        AccountState.NEEDS_RECONNECT,
        "calendar_sync.identity_changed",
    )
    assert account.identity_digest == kept
    assert await masters(real_db, at.calendar_id) == []
    assert "changes" not in named.calls[2:]

    await _consent_again(real_db, at.account_id, clock)  # still not hers: stays refused
    assert (await sync(real_db, named, at, clock)).outcome == "needs_reconnect"

    named.subject = ANNA  # her own account again
    await _consent_again(real_db, at.account_id, clock)
    assert (await sync(real_db, named, at, clock)).outcome == "synced"
    assert [e.title for e in await masters(real_db, at.calendar_id)] == ["Fremdes Konto"]


async def test_a_digest_under_the_previous_key_still_counts(
    real_db: RealDb,
    named: NamedProvider,
    clock: SettableClock,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    at = await linked(real_db, named, clock)
    await sync(real_db, named, at, clock)
    old = get_settings().secret_key
    monkeypatch.setattr(get_settings(), "secret_key", SecretStr("n" * 48))
    monkeypatch.setattr(get_settings(), "secret_key_previous", old)
    assert (await sync(real_db, named, at, clock)).outcome == "synced"
    kept = (await account_of(real_db, at.account_id)).identity_digest
    assert kept == identity.digest(Provider.CALDAV, ANNA, get_settings().secret_key)


def test_no_key_gives_no_digest() -> None:
    with pytest.raises(identity.KeyMissing):
        identity.digest(Provider.GOOGLE, ANNA, None)


async def test_listing_another_accounts_calendars_is_refused(
    syncing: Syncing, session: AsyncSession, monkeypatch: pytest.MonkeyPatch
) -> None:
    named = NamedProvider()
    named.calendar("cal-1")
    monkeypatch.setitem(providers.PROVIDERS, "caldav", named)
    made = await connect(syncing.client)
    path = f"{ACCOUNTS}/{made['id']}/remote-calendars"
    assert (await syncing.client.get(path)).status_code == 200  # nothing kept yet
    account = await session.get(CalendarAccount, uuid.UUID(made["id"]))
    assert account is not None
    account.identity_digest = identity.digest("caldav", ANNA, get_settings().secret_key)
    account.identity_key = identity.key_print(get_settings().secret_key)
    await session.flush()
    assert (await syncing.client.get(path)).status_code == 200
    named.subject = OTHER
    r = await syncing.client.get(path)
    assert (r.status_code, r.json()["error"]["code"]) == (502, identity.IDENTITY_CHANGED)


async def test_a_digest_under_an_unknown_key_is_learned_anew_and_audited(
    real_db: RealDb,
    named: NamedProvider,
    clock: SettableClock,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    at = await linked(real_db, named, clock)
    await sync(real_db, named, at, clock)
    first = await account_of(real_db, at.account_id)
    old, new = get_settings().secret_key, SecretStr("u" * 48)
    assert first.identity_key == identity.key_print(old)
    monkeypatch.setattr(get_settings(), "secret_key", new)
    monkeypatch.setattr(get_settings(), "secret_key_previous", old)
    async with real_db.database.session_factory() as session, session.begin():
        await rotate_secrets(session)  # the access under the new key; the digest stays
    monkeypatch.setattr(get_settings(), "secret_key_previous", None)  # the old key gone
    assert (await sync(real_db, named, at, clock)).outcome == "synced"
    account = await account_of(real_db, at.account_id)
    assert account.identity_key == identity.key_print(new) != first.identity_key
    assert account.identity_digest == identity.digest(Provider.CALDAV, ANNA, new)
    async with real_db.database.session_factory() as session:
        audited = await session.scalars(
            select(AuditLog.action).where(AuditLog.target_id == at.account_id)
        )
        assert list(audited) == ["calendar.account_identity_relearned"]
    named.subject = OTHER  # learned anew, still judged: another account is refused
    assert (await sync(real_db, named, at, clock)).outcome == "needs_reconnect"


async def test_without_a_key_the_round_fails_and_is_no_other_account(
    real_db: RealDb,
    named: NamedProvider,
    clock: SettableClock,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    at = await linked(real_db, named, clock)
    await sync(real_db, named, at, clock)
    monkeypatch.setattr(get_settings(), "secret_key", None)
    assert (await sync(real_db, named, at, clock)).outcome == "failed"
    account = await account_of(real_db, at.account_id)
    assert (account.state, account.last_code) == (AccountState.ACTIVE, identity.KEY_MISSING)


async def test_listing_without_a_key_says_the_key_is_missing(
    syncing: Syncing, session: AsyncSession, monkeypatch: pytest.MonkeyPatch
) -> None:
    named = NamedProvider()
    named.calendar("cal-1")
    monkeypatch.setitem(providers.PROVIDERS, "caldav", named)
    made = await connect(syncing.client)
    path = f"{ACCOUNTS}/{made['id']}/remote-calendars"
    account = await session.get(CalendarAccount, uuid.UUID(made["id"]))
    assert account is not None
    account.identity_digest = identity.digest("caldav", ANNA, get_settings().secret_key)
    account.identity_key = identity.key_print(get_settings().secret_key)
    await session.flush()
    monkeypatch.setattr(get_settings(), "secret_key", None)
    r = await syncing.client.get(path)
    assert (r.status_code, r.json()["error"]["code"]) == (502, identity.KEY_MISSING)
