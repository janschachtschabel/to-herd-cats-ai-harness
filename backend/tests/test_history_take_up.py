"""Re-checks RC2-18-1 and RC2-18-4: what a run's take-up gives it is journaled once
(its `mark` event, `take_up.py`), so a take-up again writes no second event and a
replay restores it; what a run read is loaded without its results' text."""

import re

import pytest
from sqlalchemy import event, select

from app.modules.agents.journal import replay
from app.modules.agents.past_runs_repository import PastRunRepository
from app.modules.agents.run_models import EventKind, Run, RunEvent, StopReason
from tests.factories_tools import tool_context
from tests.factories_writing import Work, alone_in
from tests.test_agent_memory import remember
from tests.test_run_policy import SECRET, call
from tests.test_run_replay import Crash, die_after, take_up_again


async def test_the_take_up_is_journaled_once_and_replayed(
    work: Work, monkeypatch: pytest.MonkeyPatch
) -> None:
    bench = work.bench
    await alone_in(work)
    await bench.locate("local")
    await remember(await tool_context(bench), work.space.id, f"Merke: {SECRET}.")
    bench.stub.state.replies.extend([call("read_conversation"), {"content": "Erledigt."}])
    await bench.say("Was weisst du?")
    die_after(monkeypatch, "call_tool")
    with pytest.raises(Crash):
        await bench.run_next()
    monkeypatch.undo()
    assert await take_up_again(bench) == StopReason.COMPLETED
    events = list(await bench.session.scalars(select(RunEvent).order_by(RunEvent.seq)))
    marks = [e for e in events if e.kind == EventKind.MARK]
    assert len(marks) == 1  # the second take-up added nothing new
    assert str(work.space.id) in marks[0].content["spaces"]  # the memory's space
    assert work.space.id in replay(events).reads.spaces
    run = await bench.session.scalar(select(Run))
    assert run is not None
    reads = (await PastRunRepository(bench.session, run.org_id).reads([run.id]))[run.id]
    assert work.space.id in reads.spaces  # what its answers carry


async def test_reads_loads_only_spaces_and_read(work: Work) -> None:
    bench = work.bench
    await bench.locate("local")
    bench.stub.state.replies.extend([call("read_conversation"), {"content": "Erledigt."}])
    await bench.say("Lies nach")
    assert await bench.run_next() == StopReason.COMPLETED
    run = await bench.session.scalar(select(Run))
    assert run is not None
    statements: list[str] = []
    connection = (await bench.session.connection()).sync_connection
    assert connection is not None

    def seen(_c: object, _cursor: object, statement: str, *_: object) -> None:
        statements.append(statement)

    event.listen(connection, "before_cursor_execute", seen)
    try:
        await PastRunRepository(bench.session, run.org_id).reads([run.id])
    finally:
        event.remove(connection, "before_cursor_execute", seen)
    (sql,) = [s for s in statements if "run_event" in s]
    assert sql.count("run_event.content[") == 2  # its `spaces` and its `read`
    assert not re.search(r"run_event\.content(?!\[)", sql)  # never the whole content
