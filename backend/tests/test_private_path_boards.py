"""What stands on a whiteboard AI may not read never reaches a model, and what stands on
any whiteboard is in no log, outbox payload or audit entry."""

import logging
from typing import Any

import pytest
from sqlalchemy import select

from app.core.outbox import EventOutbox
from app.modules.agents.run_models import StopReason
from app.modules.ai.models import AiPolicy
from app.modules.audit.models import AuditLog
from tests.factories_boards import change, joined, new_board, note
from tests.factories_tools import call
from tests.factories_writing import Work

SECRET = "Tiefseegeheimnis"
LABEL = "Quastenflosser"
TITLE = "Hinterlegt"


async def _board(work: Work) -> dict[str, Any]:
    board = await new_board(work.admin, work.space.id, TITLE)
    a, b = note(SECRET), note(f"{SECRET} zwei", x=300)
    await change(work.admin, board["id"], create=[a, b, joined(a, b, LABEL)])
    return board


async def _run(work: Work, board: dict[str, Any]) -> StopReason | None:
    work.bench.stub.state.replies.extend(
        [
            call("list_boards"),
            call("read_board", board_id=board["id"]),
            call("suggest_board_notes", board_id=board["id"], notes=[{"text": "Neues"}]),
            {"content": "Fertig."},
        ]
    )
    await work.bench.say("Lies das Whiteboard")
    return await work.bench.run_next()


async def test_an_open_board_reaches_the_model_and_nothing_else(
    work: Work, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.DEBUG, logger="app")
    board = await _board(work)
    assert await _run(work, board) == StopReason.COMPLETED
    sent = work.bench.stub.state.texts()
    assert SECRET in sent and TITLE in sent and LABEL in sent
    session = work.bench.session
    said = [str(p) for p in await session.scalars(select(EventOutbox.payload))]
    said += [str(d) for d in await session.scalars(select(AuditLog.details))]
    said += [r.getMessage() + str(r.__dict__) for r in caplog.records]
    assert not [s for s in said if SECRET in s or LABEL in s or "Neues" in s]


@pytest.mark.parametrize("how", ["none", "restricted", "locked", "deleted"])
async def test_a_board_ai_may_not_read_never_reaches_the_model(work: Work, how: str) -> None:
    board = await _board(work)
    path, version = f"/api/boards/{board['id']}", board["version"]
    if how == "none":
        work.space.ai_policy = AiPolicy.NONE
    elif how == "restricted":
        work.space.ai_policy = AiPolicy.RESTRICTED
        work.space.allowed_locations = ["local"]  # the bench's connection is elsewhere
    elif how == "locked":
        r = await work.admin.patch(path, json={"no_ai": True, "version": version})
        assert r.status_code == 200, r.text
    else:
        r = await work.admin.delete(path, params={"version": version})
        assert r.status_code == 204, r.text
    await work.bench.session.flush()
    assert await _run(work, board) in (StopReason.COMPLETED, StopReason.POLICY_BLOCKED)
    sent = work.bench.stub.state.texts()
    for word in (SECRET, LABEL, TITLE):
        assert word not in sent, (how, word)
