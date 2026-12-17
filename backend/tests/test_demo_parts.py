"""The demo's parts (`app.demo.build.seed(..., admin=, parts=)`, plan Schlusspaket
Task 2): a caller that signed the admin in already passes her client, and the parts it
leaves out are not built, nor the parts that need them."""

from collections.abc import Awaitable, Callable

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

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
    with pytest.raises(ValueError, match="unknown demo part"):
        built_parts(frozenset({"pages", "everything"}))
