"""Plan M10 decision 20, task 18: `calendars/agent_sight.py` is the one place that reads
with the asking person's actor without the run's scope, and only where she is alone
with the agent. Checked in the code (no other module drops an actor's scope, builds an
actor without one on a run's path, or imports `agent_sight` but the calendar tools)
and in a call (outside the DM alone, the reader keeps the run's scope)."""

import ast
from pathlib import Path

import app
from app.modules.calendars import agent_sight
from tests.factories_agent_calendar import ctx_in
from tests.factories_agents import Bench
from tests.factories_spaces import MakeSpace
from tests.test_run_scope_places import channel_in

ROOT = Path(app.__file__).parent
SIGHT = Path("modules/calendars/agent_sight.py")
# Where a run's (or a token's) calls are served: an actor built here must carry a scope.
RUN_PATHS = ("modules/agents", "modules/mcp_tools", "runtime", "mcp")
# Who may import `agent_sight`: the calendar tools (`/mcp` serves them, task 20: it
# imports the tools, never `agent_sight`); the writing tools' checks (task 19: her own
# calendar is written with `AgentSight.writer`, only alone and released).
IMPORTERS = {
    Path("modules/agents/toolbox/calendar_reading.py"),
    Path("modules/agents/toolbox/calendar_write_checks.py"),
}


def _imports(path: Path) -> set[str]:
    """Every module a file imports, `from a import b` also as `a.b`."""
    found: set[str] = set()
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Import):
            found |= {alias.name for alias in node.names}
        elif isinstance(node, ast.ImportFrom) and node.module:
            found |= {node.module, *(f"{node.module}.{a.name}" for a in node.names)}
    return found


def _calls(path: Path) -> list[ast.Call]:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    return [node for node in ast.walk(tree) if isinstance(node, ast.Call)]


def _name(call: ast.Call) -> str:
    func = call.func
    return func.attr if isinstance(func, ast.Attribute) else getattr(func, "id", "")


def _drops_scope(call: ast.Call) -> bool:
    """`replace(actor, read_scope=…)` or `Actor(…, read_scope=None)`."""
    return any(k.arg == "read_scope" for k in call.keywords) and _name(call) in (
        "replace",
        "Actor",
    )


def _unscoped_actor(call: ast.Call) -> bool:
    """`Actor(org, principal, role, groups)` without a read scope, or `actor_for`."""
    if _name(call) == "actor_for":
        return True
    scoped = len(call.args) >= 5 or any(k.arg == "read_scope" for k in call.keywords)
    return _name(call) == "Actor" and not scoped


def test_only_agent_sight_reads_with_the_askers_unscoped_actor() -> None:
    files = sorted(ROOT.rglob("*.py"))
    dropping = {str(p.relative_to(ROOT)) for p in files for c in _calls(p) if _drops_scope(c)}
    assert dropping == {str(SIGHT)}
    on_run_paths = {
        str(p.relative_to(ROOT))
        for p in files
        if str(p.relative_to(ROOT)).startswith(RUN_PATHS)
        for c in _calls(p)
        if _unscoped_actor(c)
    }
    assert on_run_paths == set()
    importers = {
        p.relative_to(ROOT)
        for p in files
        if any(name.endswith("calendars.agent_sight") for name in _imports(p))
    }
    assert importers == IMPORTERS


def test_no_tool_hands_the_reader_to_a_service() -> None:
    """Re-check of task 19: `AgentSight.reader` (alone with her, her actor without the
    run's scope) serves `agent_sight`'s own reading; a tool writes only with `writer`
    (narrowed) or the run's actor, so no code on a run's path touches `.reader`."""
    touching = {
        str(p.relative_to(ROOT))
        for p in sorted(ROOT.rglob("*.py"))
        if str(p.relative_to(ROOT)).startswith(RUN_PATHS)
        for node in ast.walk(ast.parse(p.read_text(encoding="utf-8")))
        if isinstance(node, ast.Attribute) and node.attr == "reader"
    }
    assert touching == set()


def test_agent_sight_does_not_depend_on_agents() -> None:
    """Review R18-4: `calendars/agent_sight.py` takes plain values, so `calendars` does
    not reach into `agents` for it (the tools pass their context's parts)."""
    assert not any(name.startswith("app.modules.agents") for name in _imports(ROOT / SIGHT))


async def test_outside_the_dm_alone_the_reader_keeps_the_runs_scope(
    bench: Bench, make_space: MakeSpace
) -> None:
    space = await make_space("team", members=[(bench.people.users["alice"], "editor")])
    await bench.join(space)
    channel = await ctx_in(bench, (await channel_in(bench, space)).id)
    seen = await agent_sight.for_call(
        channel.session, channel.actor, channel.location, alone_with=await channel.alone_with()
    )
    assert seen.reader is channel.actor and seen.reader.read_scope is not None
    alone = await ctx_in(bench)
    assert await alone.alone_with() == bench.people.users["alice"].id
    there = await agent_sight.for_call(
        alone.session, alone.actor, alone.location, alone_with=await alone.alone_with()
    )
    assert there.reader.read_scope is None and there.reader.principal == alone.actor.principal


async def test_a_client_from_outside_reads_with_the_tokens_own_actor(
    bench: Bench, make_space: MakeSpace
) -> None:
    """Task 20: `/mcp` is no place and nobody is alone there; `for_client` keeps the
    token's actor with its scope and treats nothing as the person's own."""
    space = await make_space("team", members=[(bench.people.users["alice"], "editor")])
    await bench.join(space)
    channel = await ctx_in(bench, (await channel_in(bench, space)).id)
    seen = await agent_sight.for_client(channel.session, channel.actor, channel.location)
    assert seen.reader is channel.actor and seen.reader.read_scope is not None
    assert not seen.alone and seen.personal_spaces == frozenset() and seen.outside
    assert seen.kinds == agent_sight.SERVED_OUTSIDE


async def test_a_writing_tool_writes_as_her_only_alone_and_released(
    bench: Bench, make_space: MakeSpace
) -> None:
    """Task 19 (review R19-4): a calendar of her personal space is written with her
    actor held to exactly that space, only where she is alone with the agent and
    released that very call; anything else, a team's space included, with the run's."""
    space = await make_space("team", members=[(bench.people.users["alice"], "editor")])
    await bench.join(space)
    channel = await ctx_in(bench, (await channel_in(bench, space)).id)
    elsewhere = await agent_sight.for_call(
        channel.session, channel.actor, channel.location, alone_with=await channel.alone_with()
    )
    alone = await ctx_in(bench)
    there = await agent_sight.for_call(
        alone.session, alone.actor, alone.location, alone_with=await alone.alone_with()
    )
    [personal] = there.personal_spaces
    assert elsewhere.writer(personal, released=True) is channel.actor
    assert there.writer(personal, released=False) is alone.actor
    assert there.writer(space.id, released=True) is alone.actor
    narrowed = there.writer(personal, released=True)
    assert narrowed.principal == alone.actor.principal
    assert narrowed.read_scope is not None and narrowed.read_scope.ids() == [personal]
    assert narrowed.write_scope is not None and narrowed.write_scope.ids() == [personal]
