"""Plan M5 rest, task 5 (decision 10, U2, U3): `read_attachment` gives a run a converted
file's text in parts, framed as a file, only where its page is readable for the run and
AI may read the file; anything else answers like an unknown id. `search` names file hits
by their id. What a run read of a file is journaled, replayed, and a lock of the file or
its page since stops the run."""

import uuid
from typing import Any

from pydantic_ai.messages import ModelMessage, ModelResponse, TextPart, ToolCallPart
from pydantic_ai.models.function import AgentInfo, FunctionModel
from sqlalchemy import update

from app.modules.agents.actor import Reads
from app.modules.agents.journal import replay
from app.modules.agents.past_runs_repository import event_reads
from app.modules.agents.read_repository import ReadRepository
from app.modules.agents.run_models import EventKind, RunEvent, StopReason
from app.modules.agents.step_records import tool_content
from app.modules.agents.toolbox import file_tools, reading
from app.modules.agents.toolbox.base import NOT_FOUND, Effect
from app.modules.agents.toolbox.catalog import CATALOG
from app.modules.agents.toolbox.skill_tools import PART_CHARS
from app.modules.ai.models import AiPolicy
from app.modules.wiki.models import Attachment
from app.runtime.loop import ToolCall, ToolResult
from app.runtime.models import wrap_model
from tests.factories_agent_drive import tool_events
from tests.factories_conversion import converted, uploaded
from tests.factories_tools import call, tool_context
from tests.factories_wiki import new_page
from tests.factories_writing import Work

WORD = "Okapischrank"


async def _file(work: Work, text: str, *, page_id: str | None = None) -> dict[str, Any]:
    pid = page_id or await work.page("Inventar")
    body = await uploaded(work.admin, {"id": pid}, "liste.txt", b"x\n")
    await converted(work.bench.session, body["id"], text)
    return body


def _args(attachment: dict[str, Any], part: int = 1) -> file_tools.ReadAttachmentArgs:
    return file_tools.ReadAttachmentArgs(attachment_id=attachment["id"], part=part)


async def test_the_catalog_has_38_tools_and_read_attachment_reads() -> None:
    assert len(CATALOG) == 38
    spec = CATALOG["read_attachment"]
    assert (spec.level, spec.effect) == (1, Effect.READ)
    assert spec.run is file_tools.read_attachment


async def test_a_file_is_read_in_parts_and_noted(work: Work) -> None:
    lines = [f"Zeile {n} {WORD}" for n in range(1500)]
    text = "\n".join(lines)
    attachment = await _file(work, text)
    ctx = await tool_context(work.bench)
    first = await file_tools.read_attachment(ctx, _args(attachment))
    assert first.source == "file"
    head, _, body = first.text.partition("\n\n")
    assert "'liste.txt'" in head and "'Inventar'" in head
    assert "part 1 of" in head and "part=2" in head
    assert len(body) <= PART_CHARS and text.startswith(body)
    parts = int(head.split("part 1 of ")[1].split(":")[0])
    whole = body
    for n in range(2, parts + 1):
        more = await file_tools.read_attachment(ctx, _args(attachment, n))
        whole += more.text.partition("\n\n")[2]
    assert whole == text
    beyond = await file_tools.read_attachment(ctx, _args(attachment, parts + 1))
    assert beyond.text == f"The file has {parts} parts."
    assert ctx.reads.attachments == {uuid.UUID(attachment["id"])}
    assert ctx.reads.pages == {uuid.UUID(attachment["page_id"])}
    assert ctx.reads.spaces == {work.space.id}
    assert first.spaces == frozenset({work.space.id})


async def test_at_most_200000_characters_reach_the_model(work: Work) -> None:
    text = ("a" * 99 + "\n") * 2_100  # 210,000 characters
    attachment = await _file(work, text)
    ctx = await tool_context(work.bench)
    first = await file_tools.read_attachment(ctx, _args(attachment))
    assert "part 1 of 29" in first.text and "longer than what can be read" in first.text


async def test_a_file_not_converted_answers_not_found_with_its_state(work: Work) -> None:
    pid = await work.page("Inventar")
    body = await uploaded(work.admin, {"id": pid}, "liste.txt", b"x\n")
    ctx = await tool_context(work.bench)
    found = await file_tools.read_attachment(ctx, _args(body))
    assert found.text == f"{NOT_FOUND} The file is not converted (queued)."
    # noted before its state is told (review M5 RA5-1)
    assert ctx.reads.attachments == {uuid.UUID(body["id"])}
    assert ctx.reads.pages == {uuid.UUID(pid)} and found.spaces == frozenset({work.space.id})


async def test_what_the_run_may_not_read_answers_like_an_unknown_id(work: Work) -> None:
    secret = "GEHEIM-7731"
    locked_file = await _file(work, secret)
    r = await work.admin.put(
        f"/api/attachments/{locked_file['id']}/ai-lock", json={"no_ai": True, "version": 1}
    )
    assert r.status_code == 200, r.text
    locked_page = await work.page("Gesperrt")
    on_locked = await _file(work, secret, page_id=locked_page)
    page = (await work.admin.get(f"/api/pages/{locked_page}")).json()
    r = await work.admin.put(
        f"/api/pages/{locked_page}/ai-lock", json={"no_ai": True, "version": page["version"]}
    )
    assert r.status_code == 200, r.text
    elsewhere = await new_page(work.admin, work.private.id, "Privat")
    published = await work.admin.post(
        f"/api/pages/{elsewhere['id']}/publish", json={"version": elsewhere["version"]}
    )
    assert published.status_code == 200, published.text
    foreign = await _file(work, secret, page_id=elsewhere["id"])
    ctx = await tool_context(work.bench)
    unknown = {"id": str(uuid.uuid4())}
    for attachment in (locked_file, on_locked, foreign, unknown):
        result = await file_tools.read_attachment(ctx, _args(attachment))
        assert result.text == NOT_FOUND, attachment
    closed = await _file(work, secret)
    work.space.ai_policy = AiPolicy.NONE
    await work.bench.session.flush()
    assert (await file_tools.read_attachment(ctx, _args(closed))).text == NOT_FOUND
    assert not ctx.reads.attachments and not ctx.reads.pages and not ctx.reads.spaces


async def test_search_names_a_file_hit_by_its_id(work: Work) -> None:
    attachment = await _file(work, f"Im {WORD} liegt alles")
    ctx = await tool_context(work.bench)
    found = await reading.search(ctx, reading.SearchArgs(query=WORD))
    assert f"- file id={attachment['id']} name='liste.txt'" in found.text
    assert "⟦" in found.text
    assert uuid.UUID(attachment["id"]) in ctx.reads.attachments
    assert uuid.UUID(attachment["page_id"]) in ctx.reads.pages


async def test_a_lock_of_the_file_or_its_page_since_blocks_what_the_run_read(
    work: Work,
) -> None:
    attachment = await _file(work, WORD)
    file_id, page_id = uuid.UUID(attachment["id"]), uuid.UUID(attachment["page_id"])
    repo = ReadRepository(work.bench.session, work.bench.agent.org_id)
    reads = Reads(pages={page_id}, attachments={file_id})
    assert not (await repo.now(reads)).blocked
    await work.bench.session.execute(
        update(Attachment).where(Attachment.id == file_id).values(no_ai=True)
    )
    assert (await repo.now(reads)).blocked
    await work.bench.session.execute(
        update(Attachment).where(Attachment.id == file_id).values(no_ai=False)
    )
    assert not (await repo.now(reads)).blocked
    assert (await repo.now(Reads(attachments={uuid.uuid4()}))).blocked  # gone


async def test_a_run_that_read_a_file_locked_since_ends_policy_blocked(work: Work) -> None:
    attachment = await _file(work, f"Kennwort {WORD}")
    calls: list[str] = []
    first = ToolCallPart("read_attachment", {"attachment_id": attachment["id"]}, tool_call_id="c1")

    async def model(messages: list[ModelMessage], info: AgentInfo) -> ModelResponse:
        calls.append(str(messages))
        if len(calls) == 1:
            return ModelResponse(parts=[first])
        if len(calls) == 2:
            await work.bench.session.execute(
                update(Attachment).where(Attachment.id == attachment["id"]).values(no_ai=True)
            )
            return ModelResponse(parts=[ToolCallPart("search", {"query": "x"}, tool_call_id="c2")])
        return ModelResponse(parts=[TextPart("sent again")])

    executor = work.bench.executor(
        make_model=lambda target, timeout: wrap_model(FunctionModel(model))
    )
    await work.bench.say("Lies die Liste")
    assert await work.bench.run_next(executor) == StopReason.POLICY_BLOCKED
    assert len(calls) == 2 and WORD in calls[1] and '<untrusted source="file"' in calls[1]
    (event,) = [e for e in await tool_events(work.bench) if e["name"] == "read_attachment"]
    assert event["read"]["attachments"] == [attachment["id"]]
    assert event["read"]["pages"] == [attachment["page_id"]]


async def test_a_run_reads_a_file_framed_as_a_file(work: Work) -> None:
    attachment = await _file(work, f"Kennwort {WORD}")
    stub = work.bench.stub.state
    stub.replies.extend(
        [call("read_attachment", attachment_id=attachment["id"]), {"content": "Ok"}]
    )
    await work.bench.say("Lies die Liste")
    assert await work.bench.run_next() == StopReason.COMPLETED
    sent = stub.texts()  # the requests' JSON: quotes escaped
    assert '<untrusted source=\\"file\\"' in sent and WORD in sent


def test_a_replay_restores_the_files_read() -> None:
    file_id, page_id = uuid.uuid4(), uuid.uuid4()
    noted = tool_content(
        1,
        ToolCall("c1", "read_attachment", {}),
        file_tools.ReadAttachmentArgs(attachment_id=file_id),
        ToolResult("file", "…", {}, frozenset()),
        5,
        ({page_id}, set(), set()),
        drive=(set(), set(), {file_id}),
    )
    assert noted["read"] == {
        "pages": [str(page_id)],
        "tickets": [],
        "drafts": [],
        "attachments": [str(file_id)],
    }
    reads = replay([RunEvent(kind=EventKind.TOOL_CALL, seq=1, content=noted)]).reads
    assert reads.attachments == {file_id} and reads.pages == {page_id}


def test_past_runs_carry_the_files_read() -> None:
    """`search_past_runs` judges a past run by what it read, its files too: one locked
    since is no hit (`ReadRepository.now` on the whole run's reads)."""
    file_id = uuid.uuid4()
    noted = event_reads({"spaces": [], "read": {"attachments": [str(file_id)]}})
    assert noted.attachments == {file_id}
