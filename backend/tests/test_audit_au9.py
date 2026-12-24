"""Audit 9: the row locks of AU2-2 against the paths that were there before.

AU9-4: since a sign-in holds the person's row before it spends her code, a feed made
with a code (which spends the code first and then takes the person's row,
`feeds._still_may_feed`) waits for it in a circle.

AU9-5: two first sign-ins of one person through a provider (two tabs, a second press)
wait for each other on her row; the second then links the identity the first has just
linked.

And two people who sign in while a new provider's keys are fetched for the first time:
the second waits for them."""

import asyncio
from datetime import timedelta
from typing import Any

import pytest
from httpx import AsyncClient
from sqlalchemy import select, update

from app.core.models_base import utcnow
from app.modules.calendars import feeds
from app.modules.oidc import keys, protocol
from app.modules.oidc.models import OidcProvider
from app.modules.totp import gate
from app.modules.users.models import User
from app.modules.users.repository import UserRepository
from tests.factories import PASSWORD
from tests.factories_feeds import SETTINGS
from tests.factories_oidc import error_of, make_provider, sign_in, start
from tests.factories_totp import enroll
from tests.real_db import MakeRealClient, RealDb, waiting_for_locks
from tests.support.clock import SettableClock
from tests.support.oidc_stub import OidcStub

LOGIN = "/api/auth/login"


async def test_a_feed_and_a_second_step_at_once_both_get_an_answer(
    real_db: RealDb,
    make_real_client: MakeRealClient,
    totp_time: SettableClock,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    owner = await make_real_client()
    r = await owner.post(LOGIN, json={"email": real_db.owner_email, "password": PASSWORD})
    assert r.status_code == 200, r.text
    r = await owner.put(SETTINGS, json={"feeds_enabled": True, "version": 1})
    assert r.status_code == 200, r.text

    member = {"email": real_db.member_email, "password": PASSWORD}
    browser = await make_real_client()
    assert (await browser.post(LOGIN, json=member)).status_code == 200
    enrolled = await enroll(browser, totp_time)
    fresh = await make_real_client()
    assert (await fresh.post(LOGIN, json=member)).status_code == 202

    spent, go_on = asyncio.Event(), asyncio.Event()
    check = gate.require_second_factor

    async def checked_then_waits(*args: object) -> None:
        await check(*args)  # type: ignore[arg-type]
        spent.set()
        await go_on.wait()

    monkeypatch.setattr(feeds, "require_second_factor", checked_then_waits)
    feed_code = enrolled.next_code()
    feed = asyncio.ensure_future(
        browser.post("/api/calendar/feeds", json={"second_factor_code": feed_code})
    )
    await spent.wait()
    step = {"code": enrolled.code(1)}  # the next step's code: accepted, and its own
    second = asyncio.ensure_future(fresh.post("/api/auth/login/second-factor", json=step))
    await waiting_for_locks(real_db, 1)
    go_on.set()
    answers = [await feed, await second]
    assert [a.status_code for a in answers] == [201, 200], [a.text for a in answers]


async def test_two_first_provider_sign_ins_at_once_both_sign_her_in(
    real_db: RealDb, make_real_client: MakeRealClient, oidc_egress: OidcStub
) -> None:
    owner = await make_real_client()
    r = await owner.post(LOGIN, json={"email": real_db.owner_email, "password": PASSWORD})
    assert r.status_code == 200, r.text
    await make_provider(owner, oidc_egress, trust_email=True)
    who = {"sub": "m-1", "email": real_db.member_email, "email_verified": True}
    owners: dict[str, Any] = {"sub": "o-1", "email": real_db.owner_email, "email_verified": True}
    first = await sign_in(await make_real_client(), oidc_egress, **owners)
    assert error_of(first) is None, first.headers  # the provider's keys are known now
    oidc_egress.state.identity = {**oidc_egress.state.identity, **who}
    tabs = []
    for _ in range(2):
        browser = await make_real_client()
        started = await start(browser)
        tabs.append((browser, oidc_egress.state.authorize(started.headers["location"])))
    async with real_db.database.session_factory() as holding:
        found = select(User).where(User.email == real_db.member_email)
        member = (await holding.scalars(found)).one()
        await UserRepository(holding).hold(member.org_id, member.id)
        answers = [
            asyncio.ensure_future(tab.get("/api/auth/oidc/stub/callback", params=query))
            for tab, query in tabs
        ]
        await waiting_for_locks(real_db, 2)
        await holding.commit()
    done = [await answer for answer in answers]
    assert [(a.status_code, error_of(a)) for a in done] == [(302, None), (302, None)], [
        a.text for a in done
    ]


async def _two_tabs(
    real_db: RealDb, make_real_client: MakeRealClient, stub: OidcStub
) -> list[tuple[AsyncClient, dict[str, str]]]:
    """The owner and the member, each approved at a provider whose keys nobody fetched."""
    owner = await make_real_client()
    r = await owner.post(LOGIN, json={"email": real_db.owner_email, "password": PASSWORD})
    assert r.status_code == 200, r.text
    await make_provider(owner, stub, trust_email=True)
    tabs = []
    for sub, email in (("o-1", real_db.owner_email), ("m-1", real_db.member_email)):
        stub.state.identity = {"sub": sub, "email": email, "email_verified": True}
        browser = await make_real_client()
        started = await start(browser)
        tabs.append((browser, stub.state.authorize(started.headers["location"])))
    return tabs


async def test_a_second_sign_in_waits_for_the_provider_s_first_keys(
    real_db: RealDb,
    make_real_client: MakeRealClient,
    oidc_egress: OidcStub,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Two people come back while a new provider's keys are fetched for the first time."""
    tabs = await _two_tabs(real_db, make_real_client, oidc_egress)
    asked, answer = asyncio.Event(), asyncio.Event()
    fetch = protocol.fetch_jwks

    async def slowly(uri: str) -> dict[str, Any]:
        asked.set()
        await answer.wait()
        return await fetch(uri)

    waited = asyncio.Event()
    pause = keys.pause

    async def pausing() -> None:
        waited.set()
        await pause()

    monkeypatch.setattr(protocol, "fetch_jwks", slowly)
    monkeypatch.setattr(keys, "pause", pausing)
    calls = [
        asyncio.ensure_future(tab.get("/api/auth/oidc/stub/callback", params=query))
        for tab, query in tabs
    ]
    await asked.wait()
    await asyncio.wait_for(waited.wait(), 10)
    answer.set()
    done = [await call for call in calls]
    assert [(a.status_code, error_of(a)) for a in done] == [(302, None), (302, None)]
    assert len(oidc_egress.state.requests("/jwks")) == 1


async def test_nobody_waits_for_a_first_fetch_that_is_over(
    real_db: RealDb,
    make_real_client: MakeRealClient,
    oidc_egress: OidcStub,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    ((tab, query), _) = await _two_tabs(real_db, make_real_client, oidc_egress)
    async with real_db.database.session_factory() as session:
        begun = utcnow() - timedelta(seconds=protocol.TIMEOUT_SECONDS + 1)
        await session.execute(update(OidcProvider).values(jwks_fetched_at=begun))
        await session.commit()

    async def never() -> None:
        raise AssertionError("waited")

    monkeypatch.setattr(keys, "pause", never)
    done = await tab.get("/api/auth/oidc/stub/callback", params=query)
    assert error_of(done) == "oidc.id_token_invalid"
