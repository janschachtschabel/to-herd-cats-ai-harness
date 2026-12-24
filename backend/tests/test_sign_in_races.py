"""Audit AU2-2: whatever opens a session holds the person's row from judging her until
the session is committed, and whatever ends her sessions holds it before it deletes
them. So a sign-in under way either sees the change (and opens nothing) or its session
is among those that end. Real transactions on separate connections."""

import asyncio
from collections.abc import Awaitable, Callable

import pytest
from httpx import AsyncClient, Response
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.actor import Actor
from app.core.config import get_settings
from app.core.principal import Principal, SystemRole
from app.core.security import verify_password
from app.modules.auth import service as auth_service
from app.modules.auth.models import UserSession
from app.modules.auth.own_sessions import OwnSessions
from app.modules.auth.service import AuthService
from app.modules.oidc import protocol
from app.modules.oidc.identities import IdentityService
from app.modules.oidc.models import OidcProvider, UserIdentity
from app.modules.oidc.service import ProviderService
from app.modules.users.models import User
from app.modules.users.repository import UserRepository
from app.modules.users.schemas import UserUpdate
from app.modules.users.service import UserService
from tests.factories import PASSWORD
from tests.factories_oidc import error_of, make_provider, sign_in, start
from tests.factories_totp import enroll
from tests.real_db import MakeRealClient, RealDb, waiting_for_locks
from tests.support.clock import SettableClock
from tests.support.oidc_stub import OidcStub

LOGIN = "/api/auth/login"
NEW_PASSWORD = "a wholly new Kennwort 91"

type End = Callable[[AsyncSession, Actor, User], Awaitable[object]]


async def _people(real_db: RealDb) -> tuple[Actor, User]:
    async with real_db.database.session_factory() as s:
        owner = (await s.scalars(select(User).where(User.email == real_db.owner_email))).one()
        member = (await s.scalars(select(User).where(User.email == real_db.member_email))).one()
    return Actor(owner.org_id, Principal.user(owner.id), SystemRole.OWNER, frozenset()), member


async def _sessions(real_db: RealDb, user: User) -> int:
    async with real_db.database.session_factory() as s:
        stmt = select(func.count()).where(UserSession.user_id == user.id)
        return int(await s.scalar(stmt) or 0)


async def _during(
    real_db: RealDb, end: End, request: Callable[[], Awaitable[Response]]
) -> Response:
    """The answer to `request`, sent while `end` has written but not committed."""
    actor, member = await _people(real_db)
    async with real_db.database.session_factory() as ending:
        await end(ending, actor, member)
        answer = asyncio.ensure_future(request())
        await waiting_for_locks(real_db, 1)
        await ending.commit()
    return await answer


async def _signed_in(client: AsyncClient, email: str) -> None:
    r = await client.post(LOGIN, json={"email": email, "password": PASSWORD})
    assert r.status_code == 200, r.text


async def _deactivate(session: AsyncSession, actor: Actor, user: User) -> None:
    await UserService(session).deactivate(actor, user.id)


async def _sign_out(session: AsyncSession, actor: Actor, user: User) -> None:
    await UserService(session).sign_out(actor, user.id, current_session=None)


async def _reset(session: AsyncSession, actor: Actor, user: User) -> None:
    data = UserUpdate(password=NEW_PASSWORD)
    await UserService(session).update(actor, user.id, data, user.version)


async def _unlink(session: AsyncSession, actor: Actor, user: User) -> None:
    identity = (await session.scalars(select(UserIdentity))).one()
    await IdentityService(session).unlink(actor, user.id, identity.id, as_admin=True)


async def _delete_provider(session: AsyncSession, actor: Actor, user: User) -> None:
    provider = (await session.scalars(select(OidcProvider))).one()
    await ProviderService(session).delete(actor, provider.id, provider.version)


async def test_a_sign_in_during_a_deactivation_leaves_no_session_for_later(
    real_db: RealDb, make_real_client: MakeRealClient
) -> None:
    client = await make_real_client()
    body = {"email": real_db.member_email, "password": PASSWORD}
    answer = await _during(real_db, _deactivate, lambda: client.post(LOGIN, json=body))
    assert answer.status_code == 401
    _, member = await _people(real_db)
    assert await _sessions(real_db, member) == 0  # nothing a reactivation would revive


async def test_a_rehash_never_replaces_a_password_set_meanwhile(
    real_db: RealDb, make_real_client: MakeRealClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(auth_service, "needs_rehash", lambda _: True)
    client = await make_real_client()
    body = {"email": real_db.member_email, "password": PASSWORD}
    answer = await _during(real_db, _reset, lambda: client.post(LOGIN, json=body))
    assert answer.status_code == 401
    _, member = await _people(real_db)
    assert member.password_hash is not None
    assert verify_password(member.password_hash, NEW_PASSWORD)


@pytest.mark.parametrize("end", [_deactivate, _sign_out, _reset])
async def test_a_second_step_during_the_end_of_all_sessions_opens_none(
    real_db: RealDb, make_real_client: MakeRealClient, totp_time: SettableClock, end: End
) -> None:
    browser = await make_real_client()
    await _signed_in(browser, real_db.member_email)
    enrolled = await enroll(browser, totp_time)
    fresh = await make_real_client()
    r = await fresh.post(LOGIN, json={"email": real_db.member_email, "password": PASSWORD})
    assert r.status_code == 202, r.text
    code = {"code": enrolled.next_code()}
    answer = await _during(
        real_db, end, lambda: fresh.post("/api/auth/login/second-factor", json=code)
    )
    assert answer.status_code == 401, answer.text
    assert answer.json()["error"]["code"] == "auth.second_factor_expired"
    _, member = await _people(real_db)
    assert await _sessions(real_db, member) == 0


@pytest.mark.parametrize(
    ("end", "code"),
    [
        (_deactivate, "oidc.account_inactive"),
        (_unlink, "oidc.flow_invalid"),
        (_delete_provider, "oidc.flow_invalid"),
    ],
)
async def test_a_provider_sign_in_during_the_end_of_all_sessions_opens_none(
    real_db: RealDb,
    make_real_client: MakeRealClient,
    oidc_egress: OidcStub,
    end: End,
    code: str,
) -> None:
    owner = await make_real_client()
    await _signed_in(owner, real_db.owner_email)
    await make_provider(owner, oidc_egress, trust_email=True)
    who = {"sub": "m-1", "email": real_db.member_email, "email_verified": True}
    first = await sign_in(await make_real_client(), oidc_egress, **who)
    assert error_of(first) is None, first.headers
    browser = await make_real_client()
    started = await start(browser)
    query = oidc_egress.state.authorize(started.headers["location"])
    answer = await _during(
        real_db, end, lambda: browser.get("/api/auth/oidc/stub/callback", params=query)
    )
    assert error_of(answer) == code, answer.headers
    _, member = await _people(real_db)
    assert await _sessions(real_db, member) == 0


async def test_a_provider_deleted_while_it_is_asked_signs_nobody_in(
    real_db: RealDb,
    make_real_client: MakeRealClient,
    oidc_egress: OidcStub,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    owner = await make_real_client()
    await _signed_in(owner, real_db.owner_email)
    await make_provider(owner, oidc_egress, trust_email=True)
    who = {"sub": "m-1", "email": real_db.member_email, "email_verified": True}
    first = await sign_in(await make_real_client(), oidc_egress, **who)
    assert error_of(first) is None, first.headers  # the provider's keys are known now
    exchange = protocol.exchange_code

    async def deleted_meanwhile(request: protocol.TokenRequest) -> str:
        actor, member = await _people(real_db)
        async with real_db.database.session_factory() as s:
            await _delete_provider(s, actor, member)
            await s.commit()
        return await exchange(request)

    monkeypatch.setattr(protocol, "exchange_code", deleted_meanwhile)
    answer = await sign_in(await make_real_client(), oidc_egress, **who)
    assert error_of(answer) == "oidc.unavailable", answer.headers
    _, member = await _people(real_db)
    assert await _sessions(real_db, member) == 0


@pytest.mark.parametrize("own", [False, True])
async def test_a_session_opened_just_before_ends_with_the_others(
    real_db: RealDb, *, own: bool
) -> None:
    """The other order: the sign-in holds the person, so signing out everywhere waits
    for its session and ends it too."""
    actor, member = await _people(real_db)
    factory = real_db.database.session_factory

    async def end() -> None:
        async with factory() as ending:
            if own:
                herself = Actor(
                    member.org_id, Principal.user(member.id), SystemRole.MEMBER, frozenset()
                )
                await OwnSessions(ending, get_settings()).end_others(herself, actor.principal.id)
            else:
                await _sign_out(ending, actor, member)
            await ending.commit()

    async with factory() as opening:
        user = await UserRepository(opening).hold(member.org_id, member.id)
        assert user is not None
        await AuthService(opening, get_settings()).open_session(user)
        ended = asyncio.create_task(end())
        await waiting_for_locks(real_db, 1)
        await opening.commit()
    await ended
    assert await _sessions(real_db, member) == 0
