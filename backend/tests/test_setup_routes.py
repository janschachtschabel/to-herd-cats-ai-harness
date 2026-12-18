"""The setup wizard's routes (plan Einrichtungsassistent, decisions 6 to 10): the
status says open and nothing else; wrong codes are 403 and counted per address; the
completion makes organisation, owner, her spaces, the mark, one audit entry and her
session; once closed, both writes are 404 before the body is validated."""

from typing import Any

import pytest
from httpx import AsyncClient
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.modules.audit.models import AuditLog
from app.modules.maintenance.cache import INACTIVE, maintenance_cache
from app.modules.maintenance.models import MaintenanceReason
from app.modules.maintenance.state import MaintenanceState
from app.modules.messaging.models import Conversation
from app.modules.orgs.models import Organization
from app.modules.setup.repository import SetupRepository
from app.modules.spaces.models import Space
from app.modules.users.models import User
from tests.factories import MakeUser
from tests.factories_feeds import AddressClient, address_client
from tests.factories_setup import Fresh, setup_body

__all__ = ["address_client"]
CSRF = {"X-Requested-With": "herd"}
WRONG = "AAAAA-AAAAA-AAAAA-AAAAA"


async def _post(client: AsyncClient, path: str, body: Any) -> Any:
    return await client.post(path, json=body, headers=CSRF)


async def _count(session: AsyncSession, model: type) -> int:
    return int(await session.scalar(select(func.count()).select_from(model)) or 0)


async def test_status_says_open_only_while_open(
    fresh: Fresh, client: AsyncClient, make_user: MakeUser
) -> None:
    assert (await client.get("/api/setup/status")).json() == {"open": True}
    await make_user(email="eine@example.com")
    assert (await client.get("/api/setup/status")).json() == {"open": False}


async def test_status_is_200_and_holds_nothing_else(client: AsyncClient) -> None:
    response = await client.get("/api/setup/status")
    assert response.status_code == 200
    assert set(response.json()) == {"open"}


async def test_a_right_code_is_204(fresh: Fresh, client: AsyncClient) -> None:
    for given in (fresh.code, fresh.code.lower().replace("-", " ")):
        assert (await _post(client, "/api/setup/code", {"code": given})).status_code == 204


async def test_a_wrong_code_is_403_and_counts(fresh: Fresh, client: AsyncClient) -> None:
    response = await _post(client, "/api/setup/code", {"code": WRONG})
    assert response.status_code == 403
    assert response.json()["error"]["code"] == "setup.code_invalid"
    assert WRONG not in response.text
    response = await _post(client, "/api/setup", setup_body(WRONG))
    assert response.status_code == 403
    assert await _count(fresh.session, User) == 0


async def test_the_31st_wrong_code_from_one_address_is_429(
    fresh: Fresh, address_client: AddressClient
) -> None:
    one, other = await address_client("203.0.113.7"), await address_client("198.51.100.9")
    limit = get_settings().login_ip_rate_limit_per_minute
    for _ in range(limit):
        assert (await _post(one, "/api/setup/code", {"code": WRONG})).status_code == 403
    held = await _post(one, "/api/setup/code", {"code": fresh.code})
    assert held.status_code == 429
    assert held.json()["error"]["code"] == "setup.limited"
    assert (await _post(other, "/api/setup/code", {"code": fresh.code})).status_code == 204


async def test_completing_makes_the_organisation_the_owner_and_her_session(
    fresh: Fresh, client: AsyncClient
) -> None:
    session = fresh.session
    response = await _post(client, "/api/setup", setup_body(fresh.code))
    assert response.status_code == 201, response.text
    me = response.json()
    assert me["user"]["email"] == "clara@example.com"
    assert me["user"]["system_role"] == "owner"
    assert (me["user"]["locale"], me["user"]["time_zone"]) == ("en", "Europe/Berlin")
    assert me["org"]["name"] == "Nordlicht GmbH"
    assert "backup.manage" in me["permissions"]
    assert get_settings().session_cookie_name in response.headers["set-cookie"]
    assert (await client.get("/api/auth/me")).json()["user"]["name"] == "Clara Berg"
    assert await _count(session, Organization) == 1
    kinds = set((await session.scalars(select(Space.kind))).all())
    assert {"personal", "open"} <= kinds
    assert await _count(session, Conversation) == 1
    row = await SetupRepository(session).row()
    assert row is not None and row.completed_at is not None
    (entry,) = (
        await session.scalars(select(AuditLog).where(AuditLog.action == "setup.completed"))
    ).all()
    assert entry.details == {"via": "wizard"}
    assert entry.target_id == entry.actor_id
    assert (await client.get("/api/setup/status")).json() == {"open": False}


async def test_names_are_kept_without_surrounding_blanks(fresh: Fresh, client: AsyncClient) -> None:
    """Stripped in the schema before the length is judged (review SB-1)."""
    body = setup_body(fresh.code, org_name="  Nordlicht GmbH\t", name="\u00a0Clara Berg ")
    response = await _post(client, "/api/setup", body)
    assert response.status_code == 201, response.text
    assert response.json()["org"]["name"] == "Nordlicht GmbH"
    assert response.json()["user"]["name"] == "Clara Berg"


@pytest.mark.parametrize(
    ("fields", "code"),
    [
        ({"password": "password1234"}, "auth.password_common"),
        ({"password": "nordlichtgmbh-73"}, "auth.password_context"),
        ({"password": "kurz"}, "validation_failed"),
        ({"time_zone": "Mars/Olympus"}, "users.invalid_time_zone"),
        ({"locale": "fr"}, "validation_failed"),
        ({"email": "keine-adresse"}, "validation_failed"),
        ({"org_name": ""}, "validation_failed"),
        ({"org_name": "   "}, "validation_failed"),
        ({"name": "\t"}, "validation_failed"),
    ],
)
async def test_a_guessable_or_short_password_is_refused_and_nothing_is_made(
    fresh: Fresh, client: AsyncClient, fields: dict[str, Any], code: str
) -> None:
    response = await _post(client, "/api/setup", setup_body(fresh.code, **fields))
    assert response.status_code == 422, response.text
    assert response.json()["error"]["code"] == code
    assert await _count(fresh.session, User) == 0
    assert await _count(fresh.session, Organization) == 0
    assert (await client.get("/api/setup/status")).json() == {"open": True}


async def _closed_answers(client: AsyncClient) -> None:
    """A body that does not validate is 404 too (the guard runs before validation, as
    `demo_guard`); only text that is no JSON at all is 422 before any dependency, as on
    every route (FastAPI decodes it first), which tells nothing the status does not."""
    for path in ("/api/setup/code", "/api/setup"):
        for body in ({"nonsense": True}, "not an object", {"code": "x" * 500}):
            response = await _post(client, path, body)
            assert response.status_code == 404, (path, body, response.text)
            assert response.json()["error"]["code"] == "setup.not_found"


async def test_once_closed_both_posts_are_404_before_the_body_is_validated(
    fresh: Fresh, client: AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    settings = get_settings()
    monkeypatch.setattr(settings, "setup_enabled", False)
    await _closed_answers(client)
    monkeypatch.setattr(settings, "setup_enabled", True)
    monkeypatch.setattr(settings, "secret_key", None)
    await _closed_answers(client)


async def test_after_the_completion_both_posts_are_404(fresh: Fresh, client: AsyncClient) -> None:
    assert (await _post(client, "/api/setup", setup_body(fresh.code))).status_code == 201
    await _closed_answers(client)
    again = await _post(client, "/api/setup", setup_body(fresh.code, email="b@example.com"))
    assert again.status_code == 404
    assert await _count(fresh.session, User) == 1


async def test_with_a_person_both_posts_are_404(
    fresh: Fresh, client: AsyncClient, make_user: MakeUser
) -> None:
    await make_user(email="eine@example.com")
    await _closed_answers(client)


async def test_in_maintenance_every_setup_route_is_503(fresh: Fresh, client: AsyncClient) -> None:
    cache = maintenance_cache()
    cache.state = MaintenanceState(active=True, reason=MaintenanceReason.RESTORE, started_at=None)
    try:
        for method, path, body in (
            ("GET", "/api/setup/status", None),
            ("POST", "/api/setup/code", {"code": fresh.code}),
            ("POST", "/api/setup", setup_body(fresh.code)),
        ):
            response = await client.request(method, path, json=body, headers=CSRF)
            assert response.status_code == 503, (path, response.text)
    finally:
        cache.state = INACTIVE
    assert await _count(fresh.session, User) == 0


async def test_without_the_csrf_header_a_post_is_403(fresh: Fresh, client: AsyncClient) -> None:
    for path, body in (
        ("/api/setup/code", {"code": fresh.code}),
        ("/api/setup", setup_body(fresh.code)),
    ):
        response = await client.post(path, json=body)
        assert response.status_code == 403
        assert response.json()["error"]["code"] == "auth.csrf"
    assert await _count(fresh.session, User) == 0
