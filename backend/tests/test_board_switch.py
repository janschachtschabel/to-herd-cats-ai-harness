"""The whiteboard switch: on from the start (Jan, 31 Dec 2026), off for everyone at once, and
nothing is lost while it is off."""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.audit.models import AuditLog
from tests.factories_boards import SETTINGS, Everyone, code, everyone, new_board

__all__ = ["everyone"]


async def _may_use(everyone: Everyone) -> bool:
    me = (await everyone.viewer.client.get("/api/auth/me")).json()
    return "board.use" in me["permissions"]


async def test_boards_are_on_without_anyone_switching_them_on(everyone: Everyone) -> None:
    settings = await everyone.admin.client.get(SETTINGS)
    assert settings.json() == {"enabled": True, "version": 1}
    assert await _may_use(everyone)


async def test_switched_off_every_board_is_gone_and_comes_back(
    everyone: Everyone, session: AsyncSession
) -> None:
    board = await new_board(everyone.editor.client, everyone.space.id)
    admin = everyone.admin.client
    off = await admin.put(SETTINGS, json={"enabled": False, "version": 1})
    assert off.json() == {"enabled": False, "version": 2}
    assert not await _may_use(everyone)
    url = f"/api/boards/{board['id']}"
    for r in (
        await everyone.editor.client.get(url),
        await everyone.editor.client.get(f"/api/spaces/{everyone.space.id}/boards"),
        await everyone.editor.client.post(
            f"/api/spaces/{everyone.space.id}/boards", json={"title": "X"}
        ),
    ):
        assert (r.status_code, code(r.json())) == (404, "board.not_found")
    stale = await admin.put(SETTINGS, json={"enabled": True, "version": 1})
    assert code(stale.json()) == "board.settings_version_conflict"
    await admin.put(SETTINGS, json={"enabled": True, "version": 2})
    assert (await everyone.editor.client.get(url)).status_code == 200
    entries = await session.scalars(select(AuditLog).where(AuditLog.action == "board.settings_set"))
    assert len(list(entries)) == 2


async def test_setting_it_as_it_is_changes_nothing(everyone: Everyone) -> None:
    same = await everyone.admin.client.put(SETTINGS, json={"enabled": True, "version": 1})
    assert same.json() == {"enabled": True, "version": 1}
