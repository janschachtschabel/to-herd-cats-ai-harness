"""Review of plan M5 rest, task 5 (search and agents read files): proofs of the
findings RA5-1 to RA5-3 in `.superpowers/sdd/m5/review-task-5.md`. Each test fails on
`m5-task5` at 2976e7b and should pass once its finding is fixed."""

import json
from typing import Any

from sqlalchemy import text
from sqlalchemy.dialects import postgresql
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.access import Actor, draft_space_ids, visible_space_ids
from app.core.principal import Principal, SystemRole
from app.modules.agents.run_models import StopReason
from app.modules.agents.toolbox import file_tools
from app.modules.ai.models import AiPolicy
from app.modules.spaces.models import SpaceKind
from app.modules.wiki.file_search_repository import FileScope, FileSearchRepository
from tests.factories_conversion import converted, uploaded
from tests.factories_spaces import MakeSpace
from tests.factories_tools import call, tool_context
from tests.factories_wiki import Wiki, new_page, publish
from tests.factories_writing import Work

SECRET = "Tiefseegeheimnis"


async def _upload(work: Work) -> dict[str, Any]:
    page = await publish(work.admin, await new_page(work.admin, work.space.id, "Hinterlegt"))
    return await uploaded(work.admin, page, "a.txt", b"x\n")


async def _restrict(work: Work) -> None:
    """The space admits only `local`; the bench's connection is elsewhere."""
    work.space.ai_policy = AiPolicy.RESTRICTED
    work.space.allowed_locations = ["local"]
    await work.bench.session.flush()


async def _ask(work: Work, **args: Any) -> tuple[StopReason | None, str]:
    stub = work.bench.stub.state
    stub.replies.extend([call("read_attachment", **args), {"content": "Fertig."}])
    await work.bench.say("Lies die Datei")
    stop = await work.bench.run_next()
    return stop, stub.texts()


async def test_ra5_1_a_restricted_files_length_never_reaches_a_connection_shut_out(
    work: Work,
) -> None:
    """RA5-1: `read_attachment` answers a part beyond the last with the file's number of
    parts, and notes neither the space nor the page: in a `restricted` space whose
    policy shuts the run's connection out, the model learns that the file exists and how
    long it is, and the run goes on (`read_page` there ends it `policy_blocked`)."""
    attachment = await _upload(work)
    await converted(work.bench.session, attachment["id"], f"{SECRET}\n" * 3000)
    await _restrict(work)
    stop, sent = await _ask(work, attachment_id=attachment["id"], part=30)
    assert "The file has" not in sent
    assert stop == StopReason.POLICY_BLOCKED


async def test_ra5_1_a_restricted_files_state_never_reaches_a_connection_shut_out(
    work: Work,
) -> None:
    """RA5-1, the other early answer: the conversion's state of a file in such a space."""
    attachment = await _upload(work)  # queued
    await _restrict(work)
    stop, sent = await _ask(work, attachment_id=attachment["id"])
    assert "not converted" not in sent
    assert stop == StopReason.POLICY_BLOCKED


def _ranking_rows(node: dict[str, Any]) -> float:
    """The rows for which a plan node computed `ts_rank_cd`, summed over the plan."""
    rows = 0.0
    if any("ts_rank_cd" in out for out in node.get("Output", [])):
        rows += node["Actual Rows"] * node["Actual Loops"]
    return rows + sum(_ranking_rows(child) for child in node.get("Plans", []))


async def test_ra5_2_files_a_reader_cannot_see_are_not_ranked_for_her(
    wiki: Wiki, session: AsyncSession, make_space: MakeSpace
) -> None:
    """RA5-2: the text match and `ts_rank_cd` run in a MATERIALIZED step before the
    page's sight is joined, so every matching file of the organisation is ranked for
    every reader. The work (and the time: measured 430-940 ms against 16-24 ms for a
    viewer who sees none of 3,000 matching files) tells her whether, and roughly in how
    many files, a word occurs where she may not read. Here: 200 matching files in a
    space the viewer does not see; no row of them may reach the ranking."""
    other = await make_space(SpaceKind.TEAM, name="Fremd", members=[])
    page = await publish(wiki.editor, await new_page(wiki.editor, wiki.space_id, "Vorlage"))
    body = await uploaded(wiki.editor, page, "vorlage.txt", b"x\n")
    for sql in (
        "CREATE TEMP TABLE many ON COMMIT DROP AS SELECT gen_random_uuid() AS id, n "
        "FROM generate_series(1, 200) n",
        "INSERT INTO page (space_id, parent_id, title, slug, path, sort_order, content_md, "
        "status, version, collab_generation, created_by_type, created_by_id, "
        "updated_by_type, updated_by_id, published_at, id, org_id, created_at, updated_at, "
        "no_ai) SELECT :other, NULL, title || m.n, slug || m.n, path || m.n, m.n, '', "
        "status, 1, 1, created_by_type, created_by_id, updated_by_type, updated_by_id, "
        "published_at, m.id, org_id, created_at, updated_at, false FROM page, many m "
        "WHERE page.id = :page",
        "INSERT INTO attachment (id, org_id, space_id, page_id, filename, mime, size, "
        "sha256, storage_key, uploaded_by_type, uploaded_by_id, created_at, no_ai, "
        "version) SELECT gen_random_uuid(), a.org_id, :other, m.id, 'f.txt', a.mime, "
        "a.size, a.sha256, a.storage_key, a.uploaded_by_type, a.uploaded_by_id, "
        "a.created_at, false, 1 FROM attachment a, many m WHERE a.id = :id",
        "INSERT INTO attachment_conversion (attachment_id, org_id, state, markdown, "
        "search_chars, next_attempt_at, converted_at) SELECT a.id, a.org_id, 'done', "
        "'Vertraulich: Kaffeesatz', 100, now(), now() FROM attachment a "
        "WHERE a.filename = 'f.txt'",
        "SELECT gin_clean_pending_list('ix_attachment_conversion_search_tsv')",
        "ANALYZE page",
        "ANALYZE attachment",
        "ANALYZE attachment_conversion",
    ):
        await session.execute(text(sql), {"page": page["id"], "id": body["id"], "other": other.id})
    user = wiki.users["viewer"]
    viewer = Actor(user.org_id, Principal.user(user.id), SystemRole(user.system_role), frozenset())
    scope = FileScope(viewer.org_id, visible_space_ids(viewer), draft_space_ids(viewer))
    repo = FileSearchRepository(session, scope)
    assert await repo.hits("Kaffeesatz", space_id=None, after=None, limit=10) == []
    stmt = repo.ranked("Kaffeesatz", space_id=None, ai=None)
    sql = stmt.compile(dialect=postgresql.dialect(), compile_kwargs={"literal_binds": True})
    explain = f"EXPLAIN (ANALYZE, VERBOSE, FORMAT JSON) {sql}"
    plan = (await session.execute(text(explain))).scalar_one()
    plan = json.loads(plan) if isinstance(plan, str) else plan
    assert _ranking_rows(plan[0]["Plan"]) == 0, "files she cannot see were ranked"


async def test_ra5_3_every_part_the_header_names_can_be_asked_for(work: Work) -> None:
    """RA5-3: `part` is at most 30, but 200,000 characters split at line ends give up
    to 34 parts (a part may end 1,000 characters early): with lines of 900 characters
    the header says "part 30 of 32: call read_attachment with part=31", which the
    arguments refuse, so the file's end can never be read."""
    attachment = await _upload(work)
    await converted(work.bench.session, attachment["id"], ("w" * 899 + "\n") * 223)
    ctx = await tool_context(work.bench)
    args = file_tools.ReadAttachmentArgs(attachment_id=attachment["id"])
    first = await file_tools.read_attachment(ctx, args)
    parts = int(first.text.split("part 1 of ")[1].split(":")[0])
    assert parts <= file_tools.MAX_PARTS, (
        f"{parts} parts, of which {file_tools.MAX_PARTS} can be read"
    )
