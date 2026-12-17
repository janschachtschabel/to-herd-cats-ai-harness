"""The demo's parts (`app.demo.build.seed(..., admin=, parts=)`, plan Schlusspaket
Task 2): a caller that signed the admin in already passes her client, and the parts it
leaves out are not built, nor the parts that need them."""

import ast
from collections.abc import Awaitable, Callable
from pathlib import Path

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

import app.demo
from app.demo.api import DemoFailed, first
from app.demo.build import PARTS, built_parts, seed
from app.modules.users.models import User
from tests.factories import PASSWORD, login
from tests.test_demo_seed import DEMO_PASSWORD, _get, _handle


async def test_seed_takes_a_signed_in_admin_and_leaves_parts_out(
    session: AsyncSession,
    make_client: Callable[..., Awaitable[AsyncClient]],
    owner_user: User,
) -> None:
    admin = await make_client(csrf=True)
    await login(admin, owner_user.email, PASSWORD)

    async def connect() -> AsyncClient:
        return await make_client(csrf=True)

    seeded = await seed(
        connect,
        admin=admin,
        people_password=DEMO_PASSWORD,
        settle=lambda: _handle(session),
        wait_seconds=0,
        parts=frozenset({"pages", "messaging"}),
    )
    assert seeded.tickets.numbers == {}
    assert seeded.sprints == {}
    assert seeded.calendar.calendar_id == ""
    assert sorted(seeded.channels) == ["projekt-kranich", "team-nord"]
    assert seeded.page_id and seeded.dm_id
    assert (await _get(admin, f"/api/spaces/{seeded.space_id}/calendars"))["items"] == []
    tickets = await _get(admin, "/api/tickets", space_id=seeded.space_id)
    assert tickets["items"] == []
    assert (await _get(admin, "/api/ai/mcp"))["enabled"] is False


def test_a_part_comes_only_with_what_it_needs() -> None:
    assert built_parts(frozenset(PARTS)) == frozenset(PARTS)
    assert built_parts(frozenset({"sprints"})) == frozenset()
    assert built_parts(frozenset({"pages", "messaging", "sprints"})) == {"pages", "messaging"}
    assert built_parts(frozenset({"pages", "automations"})) == {"pages"}
    assert built_parts(frozenset({"calendar", "drive"})) == {"calendar"}
    # RW1-1: the automations filter by the tag „kranich" the tickets part makes.
    assert built_parts(frozenset({"pages", "messaging", "ai", "automations"})) == {
        "pages",
        "messaging",
        "ai",
    }
    with pytest.raises(ValueError, match="unknown demo part"):
        built_parts(frozenset({"pages", "everything"}))


def test_a_lookup_that_finds_nothing_fails_in_words() -> None:
    # RW1-1: a missing status, tag or calendar is a `DemoFailed` naming it, never a
    # `StopIteration` out of a coroutine.
    assert first([{"n": 1}, {"n": 2}], lambda item: item["n"] == 2, "two") == {"n": 2}
    with pytest.raises(DemoFailed, match=r"^demo\.missing\.tag_kranich$"):
        first([], lambda item: True, "tag_kranich")


def test_no_builder_looks_up_with_a_bare_next() -> None:
    root = Path(app.demo.__file__).parent
    bare = {
        f"{path.name}:{node.lineno}"
        for path in sorted(root.rglob("*.py"))
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8")))
        if isinstance(node, ast.Call)
        and isinstance(node.func, ast.Name)
        and node.func.id == "next"
        and len(node.args) < 2
    }
    assert bare == set()
