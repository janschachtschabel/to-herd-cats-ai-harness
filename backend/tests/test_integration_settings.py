"""The organisation's integration switches (plan M11 decisions 4 and 5): `drive.connect`
and `mail.connect` are derived, every active person but guests while the switch for it
is on (both off by default); each switch is set with its own manage right
(`drive.manage`, `mail.manage`), audited, at the row's version. The space rights of
drive and mail follow the space roles."""

from typing import Any

import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.access import Action, Actor, can
from app.core.permissions import SYSTEM_ROLE_ACTIONS
from app.core.principal import Principal, SystemRole
from app.modules.audit.models import AuditLog
from app.modules.integrations.repository import IntegrationSettingRepository
from app.modules.integrations.standing import Switch, may_connect
from app.modules.users.models import User
from tests.factories import MakeUser
from tests.factories_calendar import actor_of
from tests.factories_integrations import SETTINGS, switch_on
from tests.factories_spaces import MakeSpace

SPACE_RIGHTS = (
    Action.DRIVE_READ,
    Action.DRIVE_MODERATE,
    Action.MAIL_READ,
    Action.MAIL_SEND,
    Action.MAIL_MODERATE,
)


async def _permissions(client: AsyncClient) -> set[str]:
    return set((await client.get("/api/auth/me")).json()["permissions"])


async def test_roles_grant_drive_and_mail_rights(
    session: AsyncSession, make_user: MakeUser, make_space: MakeSpace
) -> None:
    """Decision 4: `drive.read` from viewer, `drive.moderate` from moderator; mail is
    read and sent from editor (a team mailbox holds outside post), moderated from
    moderator."""
    viewer, editor, moderator, member = [await make_user() for _ in range(4)]
    team = await make_space(
        "team", members=[(viewer, "viewer"), (editor, "editor"), (moderator, "moderator")]
    )
    open_ = await make_space("open")
    expected = {  # (drive read, drive moderate, mail read, mail send, mail moderate)
        viewer.id: ((True, False, False, False, False), (True, False, False, False, False)),
        editor.id: ((True, False, True, True, False), (True, False, False, False, False)),
        moderator.id: ((True, True, True, True, True), (True, False, False, False, False)),
        member.id: ((False,) * 5, (True, False, False, False, False)),
    }
    for user in (viewer, editor, moderator, member):
        actor = await actor_of(session, user)
        for space, rights in zip((team, open_), expected[user.id], strict=True):
            held = tuple([await can(session, actor, a, space.id) for a in SPACE_RIGHTS])
            assert held == rights, (user.name, space.kind)
    admin = await actor_of(session, await make_user(SystemRole.ADMIN))
    for action in SPACE_RIGHTS:
        assert await can(session, admin, action, team.id)
    for action in (Action.DRIVE_MANAGE, Action.MAIL_MANAGE):
        assert await can(session, admin, action)
        assert not await can(session, await actor_of(session, member), action)


async def test_the_connect_rights_follow_the_switches_and_exclude_guests(
    session: AsyncSession,
    owner: AsyncClient,
    member_client: AsyncClient,
    guest_client: AsyncClient,
    owner_user: User,
    make_user: MakeUser,
) -> None:
    for client in (owner, member_client, guest_client):
        held = await _permissions(client)
        assert not held & {"drive.connect", "mail.connect"}  # off by default
    assert {"drive.manage", "mail.manage"} <= await _permissions(owner)
    assert (await owner.get(SETTINGS)).json() == {
        "drive_enabled": False,
        "mail_enabled": False,
        "obsidian_enabled": False,
        "version": 1,
    }
    found = await switch_on(owner, drive=True, mail=None)
    assert found == {
        "drive_enabled": True,
        "mail_enabled": False,
        "obsidian_enabled": False,
        "version": 2,
    }
    assert "drive.connect" in await _permissions(member_client)
    assert "mail.connect" not in await _permissions(member_client)
    assert "drive.connect" not in await _permissions(guest_client)  # guests never
    await switch_on(owner, drive=None, mail=True)
    assert {"drive.connect", "mail.connect"} <= await _permissions(owner)
    assert {"drive.connect", "mail.connect"} <= await _permissions(member_client)
    assert not await _permissions(guest_client) & {"drive.connect", "mail.connect"}
    gone = await make_user(is_active=False)
    actor = Actor(gone.org_id, Principal.user(gone.id), SystemRole.MEMBER, frozenset())
    for action in (Action.DRIVE_CONNECT, Action.MAIL_CONNECT):
        assert not await can(session, actor, action)  # deactivated: no
    # The connect paths read the standing with the switch held FOR SHARE.
    repo = IntegrationSettingRepository(session, owner_user.org_id)
    held_drive = await repo.standing_held(owner_user.id, Switch.DRIVE)
    assert held_drive is not None and may_connect(held_drive)
    assert await repo.standing_held(gone.id, Switch.MAIL) is not None
    assert not may_connect(await repo.standing_held(gone.id, Switch.MAIL))  # type: ignore[arg-type]
    entries = (
        await session.scalars(
            select(AuditLog)
            .where(AuditLog.action == "integrations.settings_set")
            .order_by(AuditLog.created_at)
        )
    ).all()
    assert [(e.target_id, e.details) for e in entries] == [
        (owner_user.org_id, {"drive_enabled": {"from": False, "to": True}}),
        (owner_user.org_id, {"mail_enabled": {"from": False, "to": True}}),
    ]
    await switch_on(owner, drive=False, mail=None)
    assert "drive.connect" not in await _permissions(member_client)
    assert "mail.connect" in await _permissions(member_client)
    again = await owner.put(SETTINGS, json={"drive_enabled": False, "version": 4})
    assert again.status_code == 200 and again.json()["version"] == 4  # nothing changed


async def test_switching_off_needs_the_right_of_that_switch(
    owner: AsyncClient,
    member_client: AsyncClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    for body in ({"drive_enabled": True, "version": 1}, {"mail_enabled": True, "version": 1}):
        r = await member_client.put(SETTINGS, json=body)
        assert (r.status_code, r.json()["error"]["code"]) == (403, "auth.permission_denied")
    assert (await member_client.get(SETTINGS)).status_code == 403
    await switch_on(owner)
    # An owner without `mail.manage` sets the drive switch, never the mail one.
    without_mail = SYSTEM_ROLE_ACTIONS[SystemRole.OWNER] - {Action.MAIL_MANAGE}
    monkeypatch.setitem(SYSTEM_ROLE_ACTIONS, SystemRole.OWNER, without_mail)
    assert (await owner.get(SETTINGS)).status_code == 200  # one of the rights reads

    async def put(body: dict[str, Any]) -> tuple[int, str | None]:
        r = await owner.put(SETTINGS, json=body)
        return r.status_code, r.json().get("error", {}).get("code")

    assert await put({"mail_enabled": False, "version": 2}) == (403, "auth.permission_denied")
    both = {"drive_enabled": False, "mail_enabled": False, "version": 2}
    assert await put(both) == (403, "auth.permission_denied")  # all or nothing
    assert await put({"drive_enabled": False, "version": 2}) == (200, None)
    current = (await owner.get(SETTINGS)).json()
    assert (current["drive_enabled"], current["mail_enabled"]) == (False, True)
    assert current["version"] == 3
    without_any = without_mail - {Action.DRIVE_MANAGE, Action.OBSIDIAN_MANAGE}
    monkeypatch.setitem(SYSTEM_ROLE_ACTIONS, SystemRole.OWNER, without_any)
    assert (await owner.get(SETTINGS)).status_code == 403


async def test_settings_with_a_stale_version_answer_409(owner: AsyncClient) -> None:
    await switch_on(owner, drive=True, mail=None)
    stale = await owner.put(SETTINGS, json={"mail_enabled": True, "version": 1})
    assert stale.status_code == 409
    error = stale.json()["error"]
    assert error["code"] == "integrations.settings_version_conflict"
    assert error["details"] == {"current_version": 2}
    assert (await owner.get(SETTINGS)).json()["mail_enabled"] is False
    for body in ({"version": 2, "drive_enabled": None}, {"version": 2, "other": True}):
        assert (await owner.put(SETTINGS, json=body)).status_code == 422
