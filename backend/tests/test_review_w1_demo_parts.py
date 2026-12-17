"""Review wave 1 (final package, Task 2), RW1-1: every part of the demo builds with exactly
the parts `NEEDS` names for it. `automations` does not: it looks up the tag „kranich“,
which only the tickets part makes (`app/demo/automations.py`, `next(...)` → StopIteration)."""

from collections.abc import Awaitable, Callable
from typing import Any

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

import app.modules.agents.router  # noqa: F401 -- registers the agent hooks
from app.demo import ai as demo_ai
from app.demo.build import NEEDS, PARTS, built_parts, seed
from app.modules.users.models import User
from tests.factories import PASSWORD, login
from tests.support.openai_stub import OpenAIStub
from tests.test_demo_ai import _runner
from tests.test_demo_seed import DEMO_PASSWORD, _handle


def _closure(part: str) -> frozenset[str]:
    found = {part}
    while True:
        more = set().union(*(NEEDS.get(p, frozenset()) for p in found)) - found
        if not more:
            return frozenset(found)
        found |= more


@pytest.mark.parametrize("part", PARTS)
async def test_each_part_builds_with_only_what_needs_names(
    part: str,
    session: AsyncSession,
    make_client: Callable[..., Awaitable[AsyncClient]],
    owner_user: User,
    openai_stub: OpenAIStub,
) -> None:
    admin = await make_client(csrf=True)
    await login(admin, owner_user.email, PASSWORD)

    async def connect() -> AsyncClient:
        return await make_client(csrf=True)

    async def script(replies: list[dict[str, Any]]) -> None:
        openai_stub.state.replies.extend(replies)

    ai = demo_ai.Ai(base_url=openai_stub.base_url, script=script, work=_runner(session))
    parts = _closure(part)
    assert built_parts(parts) == parts
    seeded = await seed(
        connect,
        admin=admin,
        people_password=DEMO_PASSWORD,
        settle=lambda: _handle(session),
        wait_seconds=0,
        parts=parts,
        ai=ai,
    )
    assert seeded.space_id


async def test_the_parts_the_administration_loads_build_together(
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
        parts=frozenset({"pages", "messaging", "tickets", "sprints", "calendar"}),
    )
    assert seeded.calendar.calendar_id and seeded.sprints
