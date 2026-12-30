"""Two people at one board at the same time: a change reaches the space's members live, ids
only, nobody else; changes sent at once all hold, each with a revision of its own."""

import asyncio
import uuid
from datetime import timedelta

from sqlalchemy import select, update

from app.core.clock import SYSTEM_CLOCK
from app.modules.boards.item_models import BoardItem
from app.modules.boards.models import Board
from app.worker.upkeep import run_upkeep
from tests.factories_boards import change, joined, new_board, note, read_all
from tests.live_helpers import LiveServer, drain
from tests.live_people import Person, make_person, team_channel
from tests.real_db import RealDb


async def test_a_change_reaches_the_spaces_members_alone(
    real_db: RealDb, live: LiveServer, pair: tuple[Person, Person]
) -> None:
    owner, member = pair
    outsider = await make_person(real_db, live, "outsider@real.example.com")
    space, _ = await team_channel(owner, member)
    board = (await new_board(owner.client, space))["id"]
    await drain(real_db.database)
    watching, not_in = await member.stream(real_db), await outsider.stream(real_db)
    await change(owner.client, board, create=[note("streng geheim")])
    await drain(real_db.database)
    event = await watching.until_event("board.changed")
    assert event.data == {"space_id": space, "board_id": board}
    await not_in.expect_nothing()
    for stream in (watching, not_in):
        await stream.close()


async def test_changes_at_once_all_hold(
    real_db: RealDb, live: LiveServer, pair: tuple[Person, Person]
) -> None:
    owner, member = pair
    space, _ = await team_channel(owner, member)
    await owner.client.put(
        f"/api/spaces/{space}/members",
        json={"member_type": "user", "member_id": member.id, "role": "editor"},
    )
    board = (await new_board(owner.client, space))["id"]
    answers = await asyncio.gather(
        *(change(p.client, board, create=[note(), note()]) for p in (owner, member) * 4)
    )
    assert max(a["revision"] for a in answers) == 16
    items = await read_all(owner.client, board)
    assert [i["revision"] for i in items] == list(range(1, 17))


async def test_deleted_boards_and_items_go_after_thirty_days(
    real_db: RealDb, live: LiveServer, pair: tuple[Person, Person]
) -> None:
    owner, member = pair
    space, _ = await team_channel(owner, member)
    kept, gone = [(await new_board(owner.client, space))["id"] for _ in range(2)]
    a, b = note(), note()
    for board in (kept, gone):
        x, y = (a, b) if board == kept else (note(), note())
        await change(owner.client, board, create=[x, y, joined(x, y)])
    await change(owner.client, kept, delete=[{"id": a["id"], "version": 1}])
    await owner.client.delete(f"/api/boards/{gone}", params={"version": 1})
    for days, left in ((29, 3), (31, 1)):
        now = SYSTEM_CLOCK.now()
        async with real_db.database.session_factory() as session:
            for table in (Board, BoardItem):
                old = update(table).where(table.deleted_at.is_not(None))
                await session.execute(old.values(deleted_at=now - timedelta(days=days)))
            await session.commit()
        await run_upkeep(real_db.database, wall=now, now=now, limit=1)
        assert len(await read_all(owner.client, kept)) == left
        async with real_db.database.session_factory() as session:
            boards = set(await session.scalars(select(Board.id)))
        assert (uuid.UUID(gone) in boards) == (days == 29)
