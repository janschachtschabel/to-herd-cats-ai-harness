"""Fetching a calendar feed (plan M10 task 8a, decision 11, I16): HTTP Basic with the
feed's token as the password, outside the session and CSRF. Every refusal is the same
401 with `WWW-Authenticate: Basic` and no body, by the same code path and the same
statements; wrong tokens count per feed and address (`FailureLimiter`, the login's
per-account limit), so a guesser locks the feed for her address alone, and per address
(the login's per-address limit); a right token is limited to
`FETCH_LIMIT` fetches in `FETCH_WINDOW` per feed (429, review R8a-3)."""

import re
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC, datetime, timedelta
from typing import Any

import pytest
from httpx import AsyncClient, Response
from sqlalchemy import event as sa_event
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncSession
from uuid_utils.compat import uuid7

from app.core.config import get_settings
from app.core.models_base import utcnow
from app.modules.calendars import feed_auth
from app.modules.calendars.feed_models import CalendarFeed
from app.modules.maintenance.cache import INACTIVE, maintenance_cache
from app.modules.maintenance.models import MaintenanceReason
from app.modules.maintenance.state import MaintenanceState
from app.modules.users.models import User
from tests.factories import MakeUser
from tests.factories_calendar import logged_in
from tests.factories_feeds import (  # noqa: F401 (a fixture)
    FEEDS,
    AddressClient,
    address_client,
    feeds_on,
    fetch,
    new_feed,
)
from tests.support.clock import SettableClock

ON = MaintenanceState(
    active=True,
    reason=MaintenanceReason.RESTORE,
    started_at=datetime(2026, 11, 16, 3, 0, tzinfo=UTC),
)


CONTROL = re.compile(r"(RELEASE |ROLLBACK TO )?SAVEPOINT ")


@contextmanager
def _counting(session: AsyncSession) -> Iterator[list[str]]:
    """The statements run on the test's connection (every request's session is on it)."""
    bind = session.bind
    assert isinstance(bind, AsyncConnection)
    sync_conn = bind.sync_connection
    assert sync_conn is not None
    statements: list[str] = []

    def _note(conn, cursor, statement, *args) -> None:  # type: ignore[no-untyped-def]
        if not CONTROL.match(statement):  # the test session's savepoints, not the app's
            statements.append(statement)

    sa_event.listen(sync_conn, "before_cursor_execute", _note)
    try:
        yield statements
    finally:
        sa_event.remove(sync_conn, "before_cursor_execute", _note)


def _refused(response: Response) -> None:
    assert response.status_code == 401, response.text
    assert response.content == b""
    assert response.headers["www-authenticate"] == 'Basic realm="calendar", charset="UTF-8"'


async def test_a_feed_needs_its_token_and_answers_401_alike(
    session: AsyncSession,
    owner: AsyncClient,
    make_user: MakeUser,
    make_client: Any,
    client: AsyncClient,
    address_client: AddressClient,  # noqa: F811
) -> None:
    await feeds_on(owner)
    people = [await make_user() for _ in range(5)]
    clients = [await logged_in(make_client, p) for p in people]
    wrong, revoked, gone, off, kept = [await new_feed(c) for c in clients]
    assert (await clients[1].delete(f"{FEEDS}/{revoked['id']}")).status_code == 204
    assert (await owner.post(f"/api/admin/users/{people[2].id}/deactivate")).status_code == 204
    tried = 0

    async def attempt(feed_id: object, password: str | None) -> list[str]:
        nonlocal tried
        tried += 1  # each from an address of its own: no address's limit is reached
        caller = await address_client(f"203.0.113.{tried}")
        with _counting(session) as statements:
            _refused(await fetch(caller, feed_id, password))
        return statements

    seen = {
        "wrong": await attempt(wrong["id"], wrong["secret"] + "x"),
        "empty": await attempt(wrong["id"], ""),
        "none": await attempt(kept["id"], None),
        "other's": await attempt(kept["id"], wrong["secret"]),
        "revoked": await attempt(revoked["id"], revoked["secret"]),
        "unknown": await attempt(uuid7(), kept["secret"]),
        "malformed": await attempt("feed", kept["secret"]),
        "deactivated": await attempt(gone["id"], gone["secret"]),
    }
    assert (await fetch(client, kept["id"], kept["secret"])).status_code == 200
    await feeds_on(owner, False)
    seen["switch off"] = await attempt(off["id"], off["secret"])
    first = next(iter(seen.values()))
    for name, statements in seen.items():
        assert statements == first, name  # one path: the same statements, in order
    await feeds_on(owner)
    _refused(await fetch(client, kept["id"], kept["secret"]))  # switching off ended it


async def test_a_deactivated_persons_feed_answers_401(
    owner: AsyncClient, member_client: AsyncClient, member: User, client: AsyncClient
) -> None:
    await feeds_on(owner)
    made = await new_feed(member_client)
    assert (await fetch(client, made["id"], made["secret"])).status_code == 200
    assert (await owner.post(f"/api/admin/users/{member.id}/deactivate")).status_code == 204
    _refused(await fetch(client, made["id"], made["secret"]))
    # Deactivating ended the feed: coming back does not bring it back.
    assert (await owner.post(f"/api/admin/users/{member.id}/reactivate")).status_code == 204
    _refused(await fetch(client, made["id"], made["secret"]))


async def test_wrong_tokens_are_counted_and_lock_the_feed_for_that_address(
    session: AsyncSession,
    owner: AsyncClient,
    member_client: AsyncClient,
    address_client: AddressClient,  # noqa: F811
) -> None:
    await feeds_on(owner)
    made = await new_feed(member_client)
    other = await new_feed(member_client)
    guesser = await address_client("203.0.113.7")
    elsewhere = await address_client("198.51.100.9")
    for _ in range(get_settings().login_rate_limit_per_minute):
        _refused(await fetch(guesser, made["id"], "herd_cal_guess"))
    _refused(await fetch(guesser, made["id"], made["secret"]))  # locked for this address
    assert (await fetch(elsewhere, made["id"], made["secret"])).status_code == 200
    # five do not lock the address's other feeds (re-check RC-M10a-2: its own number)
    assert (await fetch(guesser, other["id"], other["secret"])).status_code == 200
    row = await session.get(CalendarFeed, made["id"])
    assert row is not None and row.revoked_at is None  # locked, not ended


async def test_wrong_tokens_for_random_ids_lock_that_address(
    owner: AsyncClient,
    member_client: AsyncClient,
    address_client: AddressClient,  # noqa: F811
) -> None:
    """Module review M10a (nit): the failure limit also counts per address, so a
    guesser who varies the feed id does not escape it; by the sign-in's number for an
    address alone (re-check RC-M10a-2)."""
    await feeds_on(owner)
    made = await new_feed(member_client)
    guesser = await address_client("203.0.113.7")
    elsewhere = await address_client("198.51.100.9")
    for _ in range(get_settings().login_ip_rate_limit_per_minute):
        _refused(await fetch(guesser, uuid7(), "herd_cal_guess"))
    _refused(await fetch(guesser, made["id"], made["secret"]))
    assert (await fetch(elsewhere, made["id"], made["secret"])).status_code == 200


async def test_a_right_token_is_limited_per_feed_and_a_wrong_one_still_401(
    owner: AsyncClient,
    member_client: AsyncClient,
    client: AsyncClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    await feeds_on(owner)
    clock = SettableClock(utcnow())
    monkeypatch.setattr(feed_auth, "LIMIT_CLOCK", clock)
    monkeypatch.setattr(feed_auth, "FETCH_LIMIT", 3)
    made, other = await new_feed(member_client), await new_feed(member_client)
    for _ in range(3):
        assert (await fetch(client, made["id"], made["secret"])).status_code == 200
    clock.advance(timedelta(minutes=4))
    limited = await fetch(client, made["id"], made["secret"])
    assert limited.status_code == 429 and limited.content == b""
    assert limited.headers["retry-after"] == "360"  # when the first fetch leaves the window
    _refused(await fetch(client, made["id"], "herd_cal_guess"))  # judged after the token
    assert (await fetch(client, other["id"], other["secret"])).status_code == 200
    clock.advance(timedelta(minutes=6, seconds=1))
    assert (await fetch(client, made["id"], made["secret"])).status_code == 200


async def test_the_feed_route_needs_no_session_and_no_csrf_token(
    owner: AsyncClient, member_client: AsyncClient, client: AsyncClient
) -> None:
    await feeds_on(owner)
    made = await new_feed(member_client)
    got = await fetch(client, made["id"], made["secret"])  # no cookie, no CSRF header
    assert got.status_code == 200, got.text
    assert got.headers["content-type"] == "text/calendar; charset=utf-8"
    assert got.headers["cache-control"] == "no-store"  # review M10a, C-9
    assert got.content.startswith(b"BEGIN:VCALENDAR")
    _refused(await fetch(member_client, made["id"], None))  # her session is no way in
    _refused(await fetch(owner, made["id"], "herd_cal_x"))


async def test_using_a_feed_notes_the_minute(
    session: AsyncSession, owner: AsyncClient, member_client: AsyncClient, client: AsyncClient
) -> None:
    await feeds_on(owner)
    made = await new_feed(member_client)
    assert (await fetch(client, made["id"], made["secret"])).status_code == 200
    stored = await session.scalar(
        select(CalendarFeed.last_used_at).where(CalendarFeed.id == made["id"])
    )
    assert stored is not None and stored.second == 0 and stored.microsecond == 0
    _refused(await fetch(client, made["id"], "herd_cal_wrong"))
    [listed] = (await member_client.get(FEEDS)).json()["items"]
    assert listed["last_used_at"] is not None


async def test_a_feed_answers_503_in_maintenance(
    owner: AsyncClient, member_client: AsyncClient, client: AsyncClient
) -> None:
    await feeds_on(owner)
    made = await new_feed(member_client)
    cache = maintenance_cache()
    cache.state = ON
    try:
        r = await fetch(client, made["id"], made["secret"])
    finally:
        cache.state = INACTIVE
    assert r.status_code == 503 and r.json()["error"]["code"] == "maintenance.active"
