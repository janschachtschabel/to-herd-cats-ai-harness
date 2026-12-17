"""Whole-app review 2 (final package task 13), angle "agents and the outside world".

G2-1: a Drive link locked for AI after a run read its file is still given to later
runs: `search_past_runs` judges a past run's hit by its pages and tickets as they are
now (`ReadRepository.now`: a page locked or trashed since is no hit) and by its
spaces' policies, but never by the Drive link the text came from. `docs/DRIVE.md`:
"Gesperrtes sieht kein Agent"."""

import uuid
from typing import Any

import pytest
from pydantic_ai.messages import ModelMessage, ModelResponse, TextPart, ToolCallPart
from pydantic_ai.models.function import AgentInfo, FunctionModel
from sqlalchemy import update

from app.modules.agents import outside_step
from app.modules.agents.journal import replay
from app.modules.agents.run_models import EventKind, RunEvent, StopReason
from app.modules.agents.step_records import TOOL_TIMED_OUT, tool_content
from app.modules.agents.toolbox.base import NOT_FOUND
from app.modules.agents.toolbox.drive_read_tool import ReadDriveFileArgs
from app.modules.drive.link_models import DriveLink
from app.runtime.loop import ToolCall, ToolResult
from app.runtime.models import wrap_model
from tests.factories_agent_calendar import ctx_in
from tests.factories_agent_drive import IN_TEXT, DriveBench, call, drive_bench, tool_events, use
from tests.factories_drive import linked_file
from tests.factories_drive_accounts import (
    _drive_stub,
    _oauth_stub,
    drive_app,
    drive_egress,
    drive_google,
    drive_stub,
    oauth_stub,
    public_url,
)

__all__ = [
    "_drive_stub",
    "_oauth_stub",
    "drive_app",
    "drive_bench",
    "drive_egress",
    "drive_google",
    "drive_stub",
    "linked_file",
    "oauth_stub",
    "public_url",
]


async def _read_in_a_run(d: DriveBench) -> None:
    read: dict[str, Any] = call("read_drive_file", link_id=d.folder["id"], file_id="f-in")
    d.bench.stub.state.replies.extend([read, {"content": "Erledigt."}])
    await d.bench.say("Lies nach")
    assert await d.bench.run_next() == StopReason.COMPLETED


async def test_g2_1_a_drive_link_locked_since_is_no_hit_of_search_past_runs(
    drive_bench: DriveBench,
) -> None:
    d = drive_bench
    await _read_in_a_run(d)
    ctx = await ctx_in(d.bench)
    before = await use(ctx, "search_past_runs", query="Protokoll")
    assert IN_TEXT.decode() in before.text  # found while the link is open
    folder = d.folder
    r = await d.bench.people.bob.patch(
        f"/api/drive/links/{folder['id']}", json={"no_ai": True, "version": folder["version"]}
    )
    assert r.status_code == 200, r.text
    ctx = await ctx_in(d.bench)
    # The file itself is gone for agents now ...
    again = await use(ctx, "read_drive_file", link_id=folder["id"], file_id="f-in")
    assert IN_TEXT.decode() not in again.text
    # ... and so must be what an earlier run read of it (as a page locked since is).
    after = await use(ctx, "search_past_runs", query="Protokoll")
    assert IN_TEXT.decode() not in after.text
    assert after.text == NOT_FOUND


async def test_g2_1_a_run_that_read_a_drive_file_locked_since_ends_policy_blocked(
    drive_bench: DriveBench,
) -> None:
    """The run that read the file stops before the model gets its text again once the
    link is locked for AI (as for a page locked meanwhile)."""
    d = drive_bench
    calls: list[str] = []
    first = ToolCallPart(
        "read_drive_file", {"link_id": d.folder["id"], "file_id": "f-in"}, tool_call_id="c1"
    )

    async def model(messages: list[ModelMessage], info: AgentInfo) -> ModelResponse:
        calls.append(str(messages))
        if len(calls) == 1:
            return ModelResponse(parts=[first])
        if len(calls) == 2:
            await d.bench.session.execute(
                update(DriveLink).where(DriveLink.id == d.folder["id"]).values(no_ai=True)
            )
            return ModelResponse(parts=[ToolCallPart("search", {"query": "x"}, tool_call_id="c2")])
        return ModelResponse(parts=[TextPart("sent again")])

    executor = d.bench.executor(make_model=lambda target, timeout: wrap_model(FunctionModel(model)))
    await d.bench.say("Lies nach")
    assert await d.bench.run_next(executor) == StopReason.POLICY_BLOCKED
    assert len(calls) == 2 and IN_TEXT.decode() in calls[1]
    read = next(e for e in await tool_events(d.bench) if e["name"] == "read_drive_file")["read"]
    assert read["drive_links"] == [d.folder["id"]]
    assert "f-in" in read["drive_files"]


def test_g2_1_a_replay_restores_the_drive_reads() -> None:
    link = uuid.uuid4()
    noted = tool_content(
        1,
        ToolCall("c1", "read_drive_file", {}),
        ReadDriveFileArgs(link_id=link),
        ToolResult("drive", "…", {}, frozenset()),
        5,
        drive=({link}, {"f-in", "d-team"}),
    )
    reads = replay([RunEvent(kind=EventKind.TOOL_CALL, seq=1, content=noted)]).reads
    assert reads.drive_links == {link} and reads.drive_files == {"f-in", "d-team"}


class _StatementTimeout(Exception):
    sqlstate = "57014"  # as asyncpg names a statement that ran past its bound


async def test_g2_3_a_read_whose_record_timed_out_counts_against_the_cap(
    drive_bench: DriveBench, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Google answered, the recording transaction ran past its bound: the entry is the
    timeout, and it carries the family the per-run cap counts (review G2-3)."""
    d = drive_bench

    async def too_slow(*args: Any, **kwargs: Any) -> Any:
        raise _StatementTimeout

    monkeypatch.setattr(outside_step, "_after", too_slow)
    await _read_in_a_run(d)
    (entry,) = [e for e in await tool_events(d.bench) if e["name"] == "read_drive_file"]
    assert entry["text"] == TOOL_TIMED_OUT
    assert entry["outside"] == "drive"
