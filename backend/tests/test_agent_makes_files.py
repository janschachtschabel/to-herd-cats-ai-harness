"""`create_document` and `create_spreadsheet` (spec `2027-01-01-word-und-excel-dateien-
design.md`): where the file goes, as whose, who is asked first, and that nothing the run
read reaches people or an AI it is not for."""

import uuid
from typing import Any

import pytest

from app.core.permissions import SpaceRole
from app.core.principal import Principal
from app.modules.agents.memory import FOLDER
from app.modules.agents.personal_mark import ReleaseFirst
from app.modules.agents.toolbox import file_target
from app.modules.agents.toolbox.base import NOT_FOUND
from app.modules.agents.toolbox.file_args import CreateDocumentArgs
from app.modules.agents.toolbox.wiki_tools import USE_UPDATE_MEMORY
from app.modules.agents.toolbox.writing import DRAFTS, LEAKS
from app.modules.ai.models import AiPolicy, DataLocation
from app.modules.spaces.models import AgentWritePolicy, Space
from app.modules.spaces.repository import SpaceRepository
from app.modules.wiki.models import Page
from tests.factories_files import LETTER, files, make, part
from tests.factories_tools import tool_context
from tests.factories_wiki import new_page
from tests.factories_writing import Work, events


async def _own(work: Work, *, member: bool = True) -> Space:
    """Alice's own space, which the agent may work in."""
    alice = work.bench.people.users["alice"]
    space = await SpaceRepository(work.bench.session).get_personal(alice.org_id, alice.id)
    assert space is not None
    if member:
        await work.bench.join(space, SpaceRole.EDITOR)
    return space


async def _page(work: Work, page_id: object) -> Page:
    page = await work.bench.session.get(Page, uuid.UUID(str(page_id)))
    assert page is not None
    return page


async def test_alone_with_her_it_goes_to_her_own_files(work: Work) -> None:
    own = await _own(work)
    result = await make(await tool_context(work.bench))
    (file,) = await files(work.bench.session)
    assert not result.failed and f"[Angebot.docx](/api/attachments/{file.id})" in result.text
    assert (file.space_id, file.filename, file.no_ai) == (own.id, "Angebot.docx", False)
    assert (file.uploaded_by_type, file.uploaded_by_id) == ("agent", work.bench.agent.id)
    page = await _page(work, file.page_id)
    assert (page.title, page.created_by_type) == ("Ablage", "agent")
    assert "Kern" in await part(file, "word/document.xml")
    (event,) = await events(work.bench.session, "attachment.uploaded")
    assert event.payload == {"attachment_id": str(file.id), "page_id": str(page.id)}
    assert event.actor_type == "agent"


async def test_a_spreadsheet_holds_its_formulas_and_results(work: Work) -> None:
    await _own(work)
    result = await make(await tool_context(work.bench), "create_spreadsheet", file_name="a/b.XLSX")
    (file,) = await files(work.bench.session)
    assert not result.failed and file.filename == "a-b.xlsx"
    sheet = await part(file, "xl/worksheets/sheet1.xml")
    assert "<f>B2*3</f><v>120</v>" in sheet and "<v>160</v>" in sheet


async def test_what_cannot_be_made_is_said_and_makes_nothing(work: Work) -> None:
    await _own(work)
    columns = [{"title": "A"}, {"title": "B"}]
    sheets = [{"name": "X", "columns": columns, "rows": [[1, "=WEBSERVICE(A2)"]]}]
    result = await make(await tool_context(work.bench), "create_spreadsheet", sheets=sheets)
    assert result.failed and "WEBSERVICE" in result.text
    assert await files(work.bench.session) == []


async def test_an_agent_that_is_not_in_her_space_says_so(work: Work) -> None:
    await _own(work, member=False)
    result = await make(await tool_context(work.bench))
    assert result.failed and result.text == file_target.NO_PLACE


async def test_a_space_that_wants_proposals_takes_files_but_on_no_other_page(work: Work) -> None:
    page = await work.page()
    ctx = await tool_context(work.bench)
    refused = await make(ctx, page_id=page)
    assert refused.text == file_target.LOOSE_ONLY
    first = await make(ctx, space_id=work.space.id)
    second = await make(ctx, space_id=work.space.id, file_name="Zweites")
    assert not first.failed and not second.failed
    assert len({f.page_id for f in await files(work.bench.session)}) == 1
    work.space.agent_write_policy = AgentWritePolicy.DIRECT
    await work.bench.session.flush()
    assert not (await make(ctx, page_id=page)).failed
    assert len(await files(work.bench.session, uuid.UUID(page))) == 1


async def test_never_where_it_may_not_write_or_ai_may_not_read(work: Work) -> None:
    work.space.agent_write_policy = AgentWritePolicy.DIRECT
    page = await _page(work, await work.page())
    memory = await _page(work, await work.page("Gedächtnis"))
    memory.path = f"{FOLDER[0]}/x"
    page.no_ai = True
    await work.bench.session.flush()
    ctx = await tool_context(work.bench)
    targets: tuple[dict[str, Any], ...] = (
        {"page_id": page.id},
        {"page_id": uuid.uuid4()},
        {"page_id": memory.id, "space_id": work.private.id},
        {"space_id": work.private.id},
    )
    texts = [(await make(ctx, **target)).text for target in targets]
    assert texts == [NOT_FOUND] * 4
    assert (await make(ctx, page_id=memory.id)).text == USE_UPDATE_MEMORY
    work.space.ai_policy = AiPolicy.NONE
    await work.bench.session.flush()
    assert (await make(ctx, space_id=work.space.id)).text == NOT_FOUND
    assert await files(work.bench.session) == []


async def test_a_locked_page_for_files_takes_none(work: Work) -> None:
    ctx = await tool_context(work.bench)
    await make(ctx, space_id=work.space.id)
    (file,) = await files(work.bench.session)
    (await _page(work, file.page_id)).no_ai = True
    await work.bench.session.flush()
    assert (await make(ctx, space_id=work.space.id)).text == NOT_FOUND
    top = await _page(work, file.page_id)
    top.no_ai = False
    await work.bench.session.flush()
    assert not (await make(ctx, space_id=work.space.id)).failed


async def test_a_viewer_agent_makes_nothing(work: Work) -> None:
    await work.bench.join(work.space, SpaceRole.VIEWER)
    ctx = await tool_context(work.bench)
    assert (await make(ctx, space_id=work.space.id)).text == NOT_FOUND


async def test_what_was_read_elsewhere_stays_with_her(work: Work) -> None:
    await _own(work)
    ctx = await tool_context(work.bench)
    ctx.reads.spaces.add(work.private.id)
    assert (await make(ctx, space_id=work.space.id)).text == LEAKS
    assert not (await make(ctx)).failed


async def test_her_own_space_read_by_somebody_else_is_no_exception(work: Work) -> None:
    own = await _own(work)
    admin = work.bench.people.users["admin"]
    await SpaceRepository(work.bench.session).set_member(
        own.id, Principal.user(admin.id), SpaceRole.VIEWER
    )
    ctx = await tool_context(work.bench)
    ctx.reads.spaces.add(work.private.id)
    assert (await make(ctx)).text == LEAKS


async def test_after_a_draft_only_where_its_editors_read(work: Work) -> None:
    await _own(work)
    work.space.agent_write_policy = AgentWritePolicy.DIRECT
    draft = await new_page(work.admin, work.space.id, "Entwurf")
    ctx = await tool_context(work.bench)
    ctx.reads.drafts.add(work.space.id)
    assert (await make(ctx, space_id=work.space.id)).text == DRAFTS
    assert not (await make(ctx, page_id=draft["id"])).failed
    assert not (await make(ctx)).failed


async def test_the_personal_mark_asks_her_even_in_her_own_space(work: Work) -> None:
    await _own(work)
    ctx = await tool_context(work.bench)
    ctx.reads.personal = True
    with pytest.raises(ReleaseFirst):
        await make(ctx)
    assert await files(work.bench.session) == []


async def test_a_file_no_ai_may_carry_on_is_locked(work: Work) -> None:
    own = await _own(work)
    work.private.ai_policy = AiPolicy.RESTRICTED
    work.private.allowed_locations = [DataLocation.LOCAL.value]
    await work.bench.session.flush()
    ctx = await tool_context(work.bench)
    ctx.reads.spaces.add(work.private.id)
    result = await make(ctx)
    (file,) = await files(work.bench.session)
    assert file.no_ai and file.space_id == own.id and "locked for AI" in result.text


async def test_a_release_is_bound_to_where_it_goes(work: Work) -> None:
    ctx = await tool_context(work.bench)
    args = CreateDocumentArgs.model_validate(LETTER | {"space_id": work.space.id})
    (subject,) = await file_target.subjects(ctx, args) or []
    assert (subject.kind, subject.id, subject.space_id) == ("space", work.space.id, work.space.id)
    unseen = CreateDocumentArgs.model_validate(LETTER | {"space_id": work.private.id})
    assert await file_target.subjects(ctx, unseen) is None
