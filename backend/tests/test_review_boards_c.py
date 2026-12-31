"""What the final review of whiteboards found (RC-…): each fails while the finding stands."""

from collections.abc import Awaitable, Callable
from pathlib import Path

from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.demo.build import seed
from app.modules.agents.approvals.summary import summary
from app.modules.agents.toolbox import board_suggesting
from app.modules.orgs.models import Organization
from app.modules.spaces.service import SpaceService
from app.modules.users.models import User
from app.ops.restore import restore_into_empty
from tests.factories import PASSWORD, login
from tests.factories_boards import SETTINGS, change, frame, joined, new_board, note
from tests.factories_demo import DemoBench, demo_bench, worker
from tests.factories_restore import AT, Target, make_archive, source_settings
from tests.factories_tools import tool_context
from tests.factories_writing import Work
from tests.real_db import MakeRealClient, RealDb
from tests.support.clock import SettableClock
from tests.test_demo_seed import DEMO_PASSWORD, _handle

__all__ = ["demo_bench", "worker"]


async def test_the_demo_loads_while_whiteboards_are_switched_off(
    demo_bench: DemoBench,  # noqa: F811
    worker: None,  # noqa: F811
) -> None:
    off = await demo_bench.owner.get(SETTINGS)
    response = await demo_bench.owner.put(
        SETTINGS, json={"enabled": False, "version": off.json()["version"]}
    )
    assert response.status_code == 200, response.text
    started = await demo_bench.load()
    assert started.status_code == 202, started.text
    load = await demo_bench.wait(90)
    assert (load["state"], load["error_code"], load["step"]) == ("done", None, load["step"]), load


async def test_an_installation_with_a_whiteboard_is_not_fresh(
    demo_bench: DemoBench,  # noqa: F811
) -> None:
    async with demo_bench.db.database.session_factory() as session, session.begin():
        org_id = await session.scalar(select(Organization.id))
        assert org_id is not None
        general = await SpaceService(session).create_general(org_id)
        assert general is not None
        general_id = str(general.id)
    before = (await demo_bench.owner.get("/api/admin/demo")).json()
    assert before["fresh"] is True, before
    await new_board(demo_bench.owner, general_id, "Unsere Strategie")
    view = (await demo_bench.owner.get("/api/admin/demo")).json()
    assert view["fresh"] is False


async def test_a_release_names_the_board_it_is_about(work: Work) -> None:
    board = await new_board(work.admin, work.space.id, "Ideensammlung")
    args = {"board_id": board["id"], "notes": [{"text": "Tee"}]}
    ctx = await tool_context(work.bench)
    subjects = await board_suggesting.suggest_subjects(
        ctx, board_suggesting.SuggestNotesArgs.model_validate(args)
    )
    assert subjects
    said = await summary(ctx, "suggest_board_notes", args, subjects)
    assert board["id"] in said


async def test_an_archive_with_whiteboards_is_restored(  # sound
    real_db: RealDb,
    make_real_client: MakeRealClient,
    target: Target,
    tmp_path: Path,
    data_dir: Path,
) -> None:
    owner = await make_real_client()
    await login(owner, real_db.owner_email)
    space = (await owner.post("/api/spaces", json={"name": "Nord", "kind": "team"})).json()
    board = await new_board(owner, space["id"], "Ideen")
    a, b = note("Kaffee"), note("Tee", x=300)
    await change(owner, board["id"], create=[a, b, frame("Alles"), joined(a, b)])
    archive = await make_archive(source_settings(tmp_path, data_dir))
    await restore_into_empty(
        target.settings, archive, without_secrets=False, clock=SettableClock(AT)
    )
    tables = await target.tables()
    assert (tables["board"], tables["board_item"]) == (1, 4)


async def test_the_english_demo_has_its_whiteboard(  # sound
    session: AsyncSession,
    make_client: Callable[..., Awaitable[AsyncClient]],
    owner_user: User,
) -> None:
    async def connect() -> AsyncClient:
        return await make_client(csrf=True)

    seeded = await seed(
        connect,
        admin_email=owner_user.email,
        admin_password=PASSWORD,
        people_password=DEMO_PASSWORD,
        settle=lambda: _handle(session),
        wait_seconds=0,
        locale="en",
        parts=frozenset({"boards"}),
    )
    clara = await make_client(csrf=True)
    await login(clara, seeded.emails["clara"], DEMO_PASSWORD)
    board = (await clara.get(f"/api/boards/{seeded.board_id}")).json()
    assert board["title"] == "Ideas for the kick-off"
