"""Boards of a space (spec 2026-12-30-whiteboard): who sees, makes, renames, locks, deletes
and brings one back; one a person may not see answers like an unknown id."""

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from uuid_utils.compat import uuid7

from app.modules.audit.models import AuditLog
from app.modules.boards import service
from tests.factories_boards import Everyone, change, code, everyone, new_board, note

__all__ = ["everyone"]


def _url(everyone: Everyone) -> str:
    return f"/api/spaces/{everyone.space.id}/boards"


async def test_readers_see_boards_and_authors_make_them(everyone: Everyone) -> None:
    refused = await everyone.viewer.client.post(_url(everyone), json={"title": "X"})
    assert refused.status_code == 403
    first = await new_board(everyone.editor.client, everyone.space.id, "  Ideen \u202e 2027 ")
    assert (first["title"], first["version"], first["no_ai"]) == ("Ideen 2027", 1, False)
    second = await new_board(everyone.editor.client, everyone.space.id, "Zweites")
    await change(everyone.editor.client, first["id"], create=[note(), note()])

    page = (await everyone.viewer.client.get(_url(everyone), params={"limit": 1})).json()
    assert [b["id"] for b in page["items"]] == [second["id"]]
    rest = await everyone.viewer.client.get(
        _url(everyone), params={"limit": 1, "cursor": page["next_cursor"]}
    )
    assert [(b["id"], b["elements"]) for b in rest.json()["items"]] == [(first["id"], 2)]
    assert rest.json()["next_cursor"] is None
    one = await everyone.viewer.client.get(f"/api/boards/{first['id']}")
    assert one.json()["title"] == "Ideen 2027"


async def test_a_title_that_shows_nothing_is_refused(everyone: Everyone) -> None:
    for title in ("", "  \u200b ", "x" * 201):
        r = await everyone.editor.client.post(_url(everyone), json={"title": title})
        assert r.status_code == 422, title


async def test_an_outsider_meets_a_board_like_an_unknown_id(everyone: Everyone) -> None:
    board = await new_board(everyone.editor.client, everyone.space.id)
    item = note()
    await change(everyone.editor.client, board["id"], create=[item])
    client = everyone.outsider.client
    for board_id in (board["id"], str(uuid7())):
        url = f"/api/boards/{board_id}"
        answers = [
            await client.get(url),
            await client.patch(url, json={"title": "X", "version": 1}),
            await client.delete(url, params={"version": 1}),
            await client.post(f"{url}/restore"),
            await client.get(f"{url}/items"),
            await client.post(
                f"{url}/changes", json={"delete": [{"id": item["id"], "version": 1}]}
            ),
        ]
        assert {(r.status_code, code(r.json())) for r in answers} == {(404, "board.not_found")}
    assert (await client.get(_url(everyone))).status_code == 404


async def test_an_admin_outside_the_space_is_audited(
    everyone: Everyone, session: AsyncSession
) -> None:
    board = await new_board(everyone.editor.client, everyone.space.id)
    assert (await everyone.admin.client.get(f"/api/boards/{board['id']}")).status_code == 200
    found = await session.scalars(select(AuditLog.action))
    assert "space.admin_access" in set(found)


async def test_renaming_goes_by_version(everyone: Everyone) -> None:
    board = await new_board(everyone.editor.client, everyone.space.id)
    url = f"/api/boards/{board['id']}"
    named = await everyone.second.client.patch(url, json={"title": "Neu", "version": 1})
    assert (named.json()["title"], named.json()["version"]) == ("Neu", 2)
    late = await everyone.editor.client.patch(url, json={"title": "Alt", "version": 1})
    assert (late.status_code, code(late.json())) == (409, "board.version_conflict")
    refused = await everyone.viewer.client.patch(url, json={"title": "Nein", "version": 2})
    assert refused.status_code == 403
    null = await everyone.editor.client.patch(url, json={"title": None, "version": 2})
    assert null.status_code == 422


async def test_only_moderators_lock_a_board_for_ai(
    everyone: Everyone, session: AsyncSession
) -> None:
    board = await new_board(everyone.editor.client, everyone.space.id)
    url = f"/api/boards/{board['id']}"
    refused = await everyone.editor.client.patch(url, json={"no_ai": True, "version": 1})
    assert refused.status_code == 403
    locked = await everyone.moderator.client.patch(url, json={"no_ai": True, "version": 1})
    assert (locked.status_code, locked.json()["no_ai"]) == (200, True)
    entry = await session.scalar(select(AuditLog).where(AuditLog.action == "board.ai_lock_set"))
    assert entry is not None and entry.details == {
        "space_id": str(everyone.space.id),
        "no_ai": True,
    }


async def test_deleting_ones_own_and_others_boards_and_the_way_back(everyone: Everyone) -> None:
    board = await new_board(everyone.editor.client, everyone.space.id)
    item = note("bleibt")
    await change(everyone.editor.client, board["id"], create=[item])
    url = f"/api/boards/{board['id']}"
    refused = await everyone.second.client.delete(url, params={"version": 1})
    assert refused.status_code == 403
    stale = await everyone.editor.client.delete(url, params={"version": 7})
    assert code(stale.json()) == "board.version_conflict"
    assert (await everyone.moderator.client.delete(url, params={"version": 1})).status_code == 204
    assert (await everyone.editor.client.get(url)).status_code == 404
    assert (await everyone.editor.client.get(_url(everyone))).json()["items"] == []
    assert (await everyone.second.client.post(f"{url}/restore")).status_code == 403
    back = await everyone.editor.client.post(f"{url}/restore")
    assert (back.status_code, back.json()["version"]) == (200, 3)
    again = await everyone.editor.client.post(f"{url}/restore")
    assert again.status_code == 404
    items = (await everyone.viewer.client.get(f"{url}/items")).json()["items"]
    assert [i["text"] for i in items] == ["bleibt"]


async def test_a_space_holds_a_limited_number_of_boards(
    everyone: Everyone, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(service, "MAX_BOARDS", 1)
    board = await new_board(everyone.editor.client, everyone.space.id)
    full = await everyone.editor.client.post(_url(everyone), json={"title": "X"})
    assert (full.status_code, code(full.json())) == (409, "board.limit")
    url = f"/api/boards/{board['id']}"
    await everyone.editor.client.delete(url, params={"version": 1})
    await new_board(everyone.editor.client, everyone.space.id, "Anderes")
    back = await everyone.editor.client.post(f"{url}/restore")
    assert code(back.json()) == "board.limit"
