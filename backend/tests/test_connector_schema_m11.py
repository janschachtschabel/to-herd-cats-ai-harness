"""What the database holds about Drive and mail connectors (plan M11 decisions 5 and
6, task 1): it refuses a space's connector of another purpose and a password outside
mail, and going below the migration removes the rows of both purposes first (a build
before it would read them as MCP ones). Migrations run inside a rolled-back
transaction."""

import uuid
from typing import Any

import pytest
from alembic import command
from sqlalchemy import text
from sqlalchemy.engine import Connection
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession

from app.core.migrations import alembic_config
from app.modules.connectors.models import Connector, Purpose
from app.modules.spaces.models import SpaceKind, SpaceRole
from tests.factories_connectors import make_connector
from tests.factories_dms import People
from tests.factories_integrations import app_of, personal_connector, space_connector, switch_on
from tests.factories_purposes import calendar_connector, sync_on
from tests.factories_spaces import MakeSpace
from tests.support.oauth_stub import OAuthStub
from tests.test_connector_purpose_schema import NOW, _app, _connector, _insert

BEFORE = "d6e1a3f7b9c2"  # m10 event proposals, the revision below


async def test_the_database_refuses_a_space_scope_for_mcp_and_a_password_outside_mail(
    oauth_ready: OAuthStub, ai_people: People, session: AsyncSession, make_space: MakeSpace
) -> None:
    """Behind the services' backs, each change alone breaks only its rule."""
    await switch_on(ai_people.admin)
    await sync_on(ai_people.admin)
    admin = ai_people.users["admin"]
    space = await make_space(SpaceKind.TEAM, members=[(admin, SpaceRole.MODERATOR)])
    shared = uuid.UUID((await make_connector(ai_people.admin))["id"])
    calendar = (await calendar_connector(session, admin)).id
    mail = (await personal_connector(session, admin, Purpose.MAIL)).id
    drive_app = await app_of(session, admin, oauth_ready, Purpose.DRIVE)
    drive_space = (await space_connector(session, admin, space.id, Purpose.DRIVE, drive_app)).id
    to_space = {"scope": "space", "owner_id": None, "space_id": space.id}
    changes: list[tuple[uuid.UUID, dict[str, Any], str]] = [
        (shared, to_space, "ck_connector_space_purpose"),
        (calendar, to_space, "ck_connector_space_purpose"),
        (shared, {"auth_kind": "password"}, "ck_connector_password_purpose"),
        (mail, {"purpose": "drive"}, "ck_connector_password_purpose"),
        (drive_space, {"space_id": None}, "ck_connector_owner"),
        (drive_space, {"owner_id": admin.id}, "ck_connector_owner"),
        (drive_space, {"scope": "shared", "space_id": None}, "ck_connector_purpose_personal"),
    ]
    for connector_id, fields, constraint in changes:
        async with session.begin_nested() as nested:
            row = await session.get(Connector, connector_id, populate_existing=True)
            assert row is not None
            for name, value in fields.items():
                setattr(row, name, value)
            with pytest.raises(IntegrityError) as broken:
                await session.flush()
            assert constraint in str(broken.value.orig), (constraint, fields)
            await nested.rollback()


def _down_and_up(connection: Connection) -> dict[str, object]:
    config = alembic_config()
    config.attributes["connection"] = connection
    org = _insert(connection, "organization", name="Alt")
    owner = _insert(
        connection,
        "app_user",
        org_id=org,
        email=f"{uuid.uuid4()}@example.com",
        name="Owner",
        system_role="member",
        is_active=True,
        locale="de",
        version=1,
    )
    space = _insert(connection, "space", org_id=org, kind="team", name="Team", version=1)
    apps = {p: _app(connection, org, p, p) for p in ("mcp", "calendar", "drive", "mail")}
    oauth = dict(auth_kind="oauth", secret_ref="enc:access", refresh_token_ref="enc:refresh")
    password = dict(auth_kind="password", secret_ref="enc:password")
    gone = [
        _connector(connection, org, owner, "drive", oauth_client_id=apps["drive"], **oauth),
        _connector(connection, org, owner, "mail", oauth_client_id=apps["mail"], **oauth),
        _connector(connection, org, owner, "mail", **password),
        _insert(
            connection,
            "connector",
            org_id=org,
            space_id=space,
            scope="space",
            name=f"mail:{uuid.uuid4()}",
            purpose="mail",
            created_at=NOW,
            updated_at=NOW,
            version=1,
            **password,
        ),
    ]
    kept = [
        _connector(connection, org, owner, "mcp", oauth_client_id=apps["mcp"], **oauth),
        _connector(connection, org, owner, "calendar", oauth_client_id=apps["calendar"], **oauth),
    ]
    connection.execute(
        text(
            "INSERT INTO integration_setting (org_id, drive_enabled, mail_enabled, version)"
            " VALUES (:o, true, true, 1)"
        ),
        {"o": org},
    )
    command.downgrade(config, BEFORE)

    def ids(table: str) -> set[uuid.UUID]:
        found = connection.execute(text(f"SELECT id FROM {table} WHERE org_id = :o"), {"o": org})
        return set(found.scalars())

    def exists(table: str) -> bool:
        return bool(connection.scalar(text("SELECT to_regclass(:t) IS NOT NULL"), {"t": table}))

    columns = connection.execute(
        text("SELECT column_name FROM information_schema.columns WHERE table_name = 'connector'")
    ).scalars()
    below = {
        "connectors": ids("connector"),
        "apps": ids("oauth_client"),
        "space_id": "space_id" in set(columns),
        "settings": exists("integration_setting"),
    }
    command.upgrade(config, "head")
    return below | {
        "gone": set(gone),
        "kept": set(kept),
        "kept_apps": {apps["mcp"], apps["calendar"]},
        "settings_after": exists("integration_setting"),
    }


async def test_downgrade_removes_drive_and_mail_connectors(engine: AsyncEngine) -> None:
    """Below the migration a `drive` or `mail` row would break the old checks (and a
    space's connector would count as a shared MCP one): the downgrade deletes those
    connectors, then those apps; the switches go with their table."""
    async with engine.connect() as connection:
        transaction = await connection.begin()
        try:
            found = await connection.run_sync(_down_and_up)
        finally:
            await transaction.rollback()
    assert found["connectors"] == found["kept"]
    assert found["apps"] == found["kept_apps"]
    assert found["space_id"] is False and found["settings"] is False
    assert found["settings_after"] is True
