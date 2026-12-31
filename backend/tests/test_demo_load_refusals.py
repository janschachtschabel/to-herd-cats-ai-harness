"""Who may load the demo and when (plan Schlusspaket Task 3, decisions 1, 4, 9; S3):
only an owner (`backup.manage`), only while HERD_DEMO_ENABLED, never twice, a weak
password never; an installation that lives already only on the typed word and with a
place for the backup before it."""

from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pytest
from httpx import AsyncClient
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.principal import SystemRole
from app.demo.models import DemoLoad, DemoState
from app.demo.roster import PEOPLE
from app.demo.standing import standing
from app.modules.agents.models import Agent, AgentKind, AgentStatus
from app.modules.audit.models import AuditLog
from app.modules.maintenance.cache import INACTIVE, maintenance_cache
from app.modules.maintenance.models import MaintenanceReason
from app.modules.maintenance.state import MaintenanceState
from tests.factories import CSRF, MakeUser, login
from tests.factories_demo import PEOPLE_PASSWORD, Installation, installation

__all__ = ["installation"]


async def _ok(client: AsyncClient, method: str, path: str, body: Any = None) -> Any:
    response = await client.request(method, path, json=body, headers=CSRF)
    assert response.status_code < 300, response.text
    return response.json() if response.content else None


async def test_a_fresh_installation_counts_as_fresh(
    session: AsyncSession, installation: Installation, owner: AsyncClient
) -> None:
    await _ok(owner, "GET", "/api/calendars")  # the default calendars are made
    assert (await standing(session, installation.org.id)).fresh is True


@pytest.mark.parametrize("made", ["ticket", "message", "space", "page"])
async def test_content_of_its_own_makes_it_not_fresh(
    session: AsyncSession, installation: Installation, owner: AsyncClient, made: str
) -> None:
    general = str(installation.general.id)
    method, path, body = {
        "ticket": ("POST", f"/api/spaces/{general}/tickets", {"title": "Erstes Ticket"}),
        "message": (
            "POST",
            f"/api/conversations/{installation.channel_id}/messages",
            {"body_md": "Hallo"},
        ),
        "space": ("POST", "/api/spaces", {"name": "Team Süd", "kind": "team"}),
        "page": ("POST", f"/api/spaces/{general}/pages", {"title": "Seite", "content_md": "x"}),
    }[made]
    await _ok(owner, method, path, body)
    assert (await standing(session, installation.org.id)).fresh is False


@pytest.mark.parametrize("made", ["person", "agent"])
async def test_people_and_agents_make_it_not_fresh(
    session: AsyncSession, installation: Installation, make_user: MakeUser, made: str
) -> None:
    """Review RW2-6: an installation with a person besides its first owner, or with an
    agent, holds something of its own and is not fresh."""
    if made == "person":
        await make_user(email="zweite@example.com", name="Zweite Person")
    else:
        session.add(
            Agent(
                org_id=installation.org.id,
                name="Helfer",
                kind=AgentKind.EXTERNAL,
                responsible_user_id=installation.owner.id,
                status=AgentStatus.ACTIVE,
                level=1,
            )
        )
        await session.flush()
    held = await standing(session, installation.org.id)
    assert held.fresh is False
    assert (held.people, held.agents) == ((1, 0) if made == "person" else (0, 1))


ROUTES = [
    ("GET", "/api/admin/demo", None),
    ("POST", "/api/admin/demo", {"people_password": PEOPLE_PASSWORD}),
    ("POST", "/api/admin/demo/lock-people", None),
]
UNKNOWN_BACKUP = "/api/backups/archives/herd-20261115T023007Z-1.0.0.tar"


@pytest.fixture
def no_backup_dir(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """A backup directory that is not there (review RM-3)."""
    monkeypatch.setattr(get_settings(), "backup_dir", tmp_path / "not-mounted")


async def _rows(session: AsyncSession) -> int:
    return int(await session.scalar(select(func.count()).select_from(DemoLoad)) or 0)


async def _load(client: AsyncClient, **body: Any) -> Any:
    return await client.post(
        "/api/admin/demo", json={"people_password": PEOPLE_PASSWORD, **body}, headers=CSRF
    )


async def test_an_admin_learns_nothing(
    installation: Installation, make_user: MakeUser, make_client: Any, session: AsyncSession
) -> None:
    admin = await make_client(csrf=True)
    await login(admin, (await make_user(SystemRole.ADMIN)).email)
    unknown = await admin.get(UNKNOWN_BACKUP)
    assert unknown.status_code == 404
    for method, path, body in ROUTES:
        response = await admin.request(method, path, json=body)
        assert response.status_code == 404, path
        assert response.json()["error"]["code"] == "backup.not_found"
        assert response.json()["error"]["message"] == unknown.json()["error"]["message"]
    assert await _rows(session) == 0


async def test_switched_off_there_is_nothing(
    installation: Installation, owner: AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(get_settings(), "demo_enabled", False)
    for method, path, body in ROUTES:
        response = await owner.request(method, path, json=body)
        assert response.status_code == 404, path
        assert response.json()["error"]["code"] == "backup.not_found"


async def test_in_maintenance_it_answers_like_everything(
    installation: Installation, owner: AsyncClient
) -> None:
    cache = maintenance_cache()
    since = datetime(2026, 12, 17, 3, 0, tzinfo=UTC)
    cache.state = MaintenanceState(active=True, reason=MaintenanceReason.RESTORE, started_at=since)
    try:
        answers = [await owner.request(m, p, json=b) for m, p, b in ROUTES]
    finally:
        cache.state = INACTIVE
    for response in answers:
        assert response.status_code == 503
        assert response.json()["error"]["code"] == "maintenance.active"


async def test_the_owner_sees_a_fresh_installation(
    installation: Installation, owner: AsyncClient, no_backup_dir: None
) -> None:
    response = await owner.get("/api/admin/demo")
    assert response.status_code == 200, response.text
    assert response.json() == {
        "enabled": True,
        "fresh": True,
        "backup_possible": False,
        "load": None,
        "people": [],
    }


@pytest.mark.parametrize(
    ("password", "reason"),
    [
        ("kurz", "auth.password_too_short"),
        ("Anna-Nord-im-Team-1", "auth.password_context"),  # Anna Nord's name
        ("password1234", "auth.password_common"),
    ],
)
async def test_a_weak_password_is_refused_before_anything(
    installation: Installation,
    owner: AsyncClient,
    session: AsyncSession,
    password: str,
    reason: str,
) -> None:
    response = await _load(owner, people_password=password)
    assert response.status_code == 422, response.text
    error = response.json()["error"]
    assert error["code"] == "demo.password_invalid"
    assert error["details"] == {"reason": reason}
    assert password not in response.text
    assert await _rows(session) == 0


async def test_not_fresh_needs_the_typed_word(
    installation: Installation,
    owner: AsyncClient,
    session: AsyncSession,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(get_settings(), "backup_dir", tmp_path)
    await _ok(owner, "POST", "/api/spaces", {"name": "Team Süd", "kind": "team"})
    assert (await owner.get("/api/admin/demo")).json()["fresh"] is False
    for confirm in (None, "", "demo", "Demo.example"):
        response = await _load(owner, confirm=confirm)
        assert response.status_code == 422, response.text
        assert response.json()["error"]["code"] == "demo.confirm_required"
    assert await _rows(session) == 0


async def test_not_fresh_needs_a_backup_place(
    installation: Installation, owner: AsyncClient, session: AsyncSession, no_backup_dir: None
) -> None:
    await _ok(owner, "POST", "/api/spaces", {"name": "Team Süd", "kind": "team"})
    response = await _load(owner, confirm="demo.example")
    assert response.status_code == 409, response.text
    assert response.json()["error"]["code"] == "demo.backup_required"
    assert await _rows(session) == 0


@pytest.mark.parametrize("left", ["row", "person"])
async def test_a_second_load_is_refused(
    installation: Installation,
    owner: AsyncClient,
    session: AsyncSession,
    make_user: MakeUser,
    no_backup_dir: None,
    left: str,
) -> None:
    if left == "row":
        session.add(
            DemoLoad(
                org_id=installation.org.id,
                state=DemoState.DONE,
                step="agents",
                requested_by=installation.owner.id,
                started_at=datetime(2026, 12, 1, tzinfo=UTC),
            )
        )
        await session.flush()
    else:  # a demo person, the row gone with an older restore
        await make_user(SystemRole.MEMBER, email="ben.berg@demo.example", name="Ben Berg")
    response = await _load(owner)
    assert response.status_code == 409, response.text
    assert response.json()["error"]["code"] == "demo.exists"


async def test_locking_deactivates_the_demo_people_only(
    installation: Installation,
    owner: AsyncClient,
    member: Any,
    make_user: MakeUser,
    make_client: Any,
    session: AsyncSession,
) -> None:
    people = [
        await make_user(SystemRole.MEMBER, email=email, name=name)
        for name, email, _role in PEOPLE.values()
    ]
    ben = await make_client(csrf=True)
    await login(ben, people[1].email)
    response = await owner.post("/api/admin/demo/lock-people")
    assert response.status_code == 200, response.text
    assert [p["active"] for p in response.json()["people"]] == [False, False, False]
    assert (await ben.get("/api/auth/me")).status_code == 401  # her sessions ended
    for person in (*people, member, installation.owner):
        await session.refresh(person)
    assert [p.is_active for p in people] == [False, False, False]
    assert member.is_active and installation.owner.is_active
    entries = await session.scalars(
        select(AuditLog.details).where(AuditLog.action == "demo.people_locked")
    )
    assert list(entries.all()) == [{"count": 3}]

    again = await owner.post("/api/admin/demo/lock-people")
    assert again.status_code == 200
    count = select(func.count()).where(AuditLog.action == "demo.people_locked")
    assert await session.scalar(count) == 1
