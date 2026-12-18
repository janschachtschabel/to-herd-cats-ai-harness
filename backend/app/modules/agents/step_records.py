"""What a run's steps record (`step_host.py`): the content of a model call's and a tool
call's `run_event` (replayed by `journal.py`), and the `run.progress` event."""

import uuid
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.outbox import EventActor, emit
from app.core.principal import Principal
from app.modules.agents.actor import Reads
from app.modules.agents.executor_repository import Claimed
from app.runtime.loop import Reply, ToolCall, ToolResult

# A tool's step that waited for a lock or ran a statement longer than its bound
# (`step_host`): what the model is told instead of the tool's result.
TOOL_TIMED_OUT = (
    "tool_timeout: the tool waited too long for data another task is changing, or took "
    "too long; nothing it did was kept. Try again later, or go on without it."
)
TIMED_OUT_SOURCE = "host"


async def progress(
    session: AsyncSession, claimed: Claimed, steps: int, *, in_place: bool = True
) -> None:
    """`run.progress` (ids and the step counter only) for whoever may see the run's
    conversation, or (`in_place` false: a heartbeat that has delivered nothing yet)
    for the person who asked alone, whose run view follows it."""
    where: dict[str, str | None] = {"conversation_id": str(claimed.conversation_id)}
    if not in_place:
        where = {"conversation_id": None, "user_id": str(claimed.user_id)}
    await emit(
        session,
        type="run.progress",
        actor=EventActor(claimed.org_id, Principal.agent(claimed.agent_id)),
        space_id=None,
        subject_type="run",
        subject_id=claimed.id,
        payload={**where, "run_id": str(claimed.id), "step": steps},
    )


Files = tuple[set[uuid.UUID], set[str], set[uuid.UUID]]
"""The Drive links, the Drive file chains and the attachments a run read."""

DriveOnly = tuple[set[uuid.UUID], set[str]]
"""The Drive links and file chains alone (the form before attachments were noted)."""


def reply_content(step: int, reply: Reply) -> dict[str, object]:
    return {
        "step": step,
        "text": reply.text,
        "tool_calls": [{"id": c.id, "name": c.name, "args": c.args} for c in reply.tool_calls],
        "tokens_in": reply.tokens_in,
        "tokens_out": reply.tokens_out,
        "tokens_cached": reply.tokens_cached,
        "duration_ms": reply.duration_ms,
        "model": reply.model,
    }


def tool_content(
    step: int,
    call: ToolCall,
    args: Any,
    result: ToolResult,
    duration_ms: int,
    read: tuple[set[uuid.UUID], set[uuid.UUID], set[uuid.UUID]] = (set(), set(), set()),
    *,
    personal: bool = False,
    own_spaces: set[uuid.UUID] | None = None,
    outside: bool = False,
    drive: Files | DriveOnly | None = None,
) -> dict[str, object]:
    """`read`: the pages, tickets and drafts' spaces the call read (new to the run);
    `personal`: its result came through the asking person's own connector (or holds
    her own rows); `own_spaces`: the spaces of her own rows it read (new to the run);
    `outside`: it brought the run something from outside (`outside_mark.py`);
    `drive`: the Drive links, file chains and attachments it read (new to the run,
    review G2-1, plan M5 rest task 5)."""
    noted: dict[str, object] = {
        "pages": sorted(str(p) for p in read[0]),
        "tickets": sorted(str(t) for t in read[1]),
        "drafts": sorted(str(d) for d in read[2]),
    }
    if personal:
        noted["personal"] = True
    if own_spaces:
        noted["own_spaces"] = sorted(str(s) for s in own_spaces)
    if outside:
        noted["outside"] = True
    links, files, *rest = drive or (set(), set(), set())
    attachments: set[uuid.UUID] = rest[0] if rest else set()
    if links:
        noted["drive_links"] = sorted(str(link) for link in links)
    if files:
        noted["drive_files"] = sorted(files)
    if attachments:
        noted["attachments"] = sorted(str(a) for a in attachments)
    content: dict[str, object] = {
        "step": step,
        "call_id": call.id,
        "name": call.name,
        "args": args.model_dump(mode="json"),
        "source": result.source,
        "attrs": result.attrs,
        "text": result.text,
        "spaces": sorted(str(space_id) for space_id in result.spaces),
        "duration_ms": duration_ms,
        "read": noted,
    }
    if result.final:
        content["final"] = True
    return content


Snapshot = tuple[tuple[set[uuid.UUID], ...], bool, bool, set[str]]


def snapshot(reads: Reads) -> Snapshot:
    sets = (
        reads.spaces,
        reads.pages,
        reads.tickets,
        reads.drafts,
        reads.own_spaces,
        reads.drive_links,
        reads.attachments,
    )
    return tuple(set(s) for s in sets), reads.personal, reads.outside, set(reads.drive_files)


def drive_seen(reads: Reads) -> Files:
    """The Drive links, Drive files and attachments the run has read so far (a copy)."""
    return set(reads.drive_links), set(reads.drive_files), set(reads.attachments)


def drive_new(reads: Reads, before: Files) -> Files:
    """What a step added to them since `before`."""
    return (
        reads.drive_links - before[0],
        reads.drive_files - before[1],
        reads.attachments - before[2],
    )


def restore(reads: Reads, saved: Snapshot) -> None:
    """What the run had read before a step that was rolled back (in place: the step's
    tool context shares the object)."""
    sets = (
        reads.spaces,
        reads.pages,
        reads.tickets,
        reads.drafts,
        reads.own_spaces,
        reads.drive_links,
        reads.attachments,
    )
    for now, then in zip(sets, saved[0], strict=True):
        now.clear()
        now.update(then)
    reads.personal = saved[1]
    reads.outside = saved[2]
    reads.drive_files.clear()
    reads.drive_files.update(saved[3])
