"""`create_page` (design `2026-12-30-agenten-selbststaendig-design.md`, S4): an agent
writes a new page and publishes it at once where the space takes direct writes, and is
told to propose elsewhere; never into a space or below a page closed to AI, nor among
an agent's memory; below a draft it stays a draft; an agent working on its own writes it
without a release."""

import uuid
from typing import Any

from sqlalchemy import select

from app.core.permissions import SpaceRole
from app.core.principal import Principal
from app.modules.agents.toolbox import wiki_creating
from app.modules.agents.toolbox.base import NOT_FOUND
from app.modules.agents.toolbox.writing import LEAKS
from app.modules.ai.models import AiPolicy
from app.modules.spaces.models import AgentWritePolicy
from app.modules.spaces.repository import SpaceRepository
from app.modules.wiki.models import Page, PageStatus, PageVersion, VersionSource
from tests.factories_tools import tool_context
from tests.factories_wiki import new_page
from tests.factories_writing import Work, events


async def _direct(work: Work) -> None:
    work.space.agent_write_policy = AgentWritePolicy.DIRECT
    await work.bench.session.flush()


def _args(space_id: object, parent_id: object = None, **over: Any) -> wiki_creating.CreatePageArgs:
    fields = {"title": "Reisekosten", "content_md": "# Neu\n", "reason": "fehlt", **over}
    return wiki_creating.CreatePageArgs(space_id=space_id, parent_id=parent_id, **fields)


async def _made(work: Work) -> Page | None:
    page: Page | None = await work.bench.session.scalar(
        select(Page).where(Page.title == "Reisekosten")
    )
    return page


async def test_a_page_is_written_and_published_at_once_as_the_agents(work: Work) -> None:
    await _direct(work)
    parent = await work.page("Handbuch")
    ctx = await tool_context(work.bench)
    before = len(await events(work.bench.session, "page.published"))
    result = await wiki_creating.create_page(ctx, _args(work.space.id, uuid.UUID(parent)))
    page = await _made(work)
    assert page is not None and str(page.id) in result.text and "published" in result.text
    assert (page.status, str(page.parent_id)) == (PageStatus.PUBLISHED, parent)
    assert (page.created_by_type, page.created_by_id) == ("agent", work.bench.agent.id)
    version = await work.bench.session.scalar(
        select(PageVersion).where(PageVersion.page_id == page.id)
    )
    assert version is not None and version.source == VersionSource.AGENT
    assert len(await events(work.bench.session, "page.published")) == before + 1


async def test_elsewhere_it_is_told_to_propose(work: Work) -> None:
    ctx = await tool_context(work.bench)
    result = await wiki_creating.create_page(ctx, _args(work.space.id))
    assert result.text == wiki_creating.PROPOSE_INSTEAD
    assert await _made(work) is None


async def test_never_where_ai_may_not_read(work: Work) -> None:
    await _direct(work)
    parent = await work.page("Gesperrt")
    ctx = await tool_context(work.bench)
    locked = await work.bench.session.get(Page, uuid.UUID(parent))
    assert locked is not None
    locked.no_ai = True
    await work.bench.session.flush()
    below = await wiki_creating.create_page(ctx, _args(work.space.id, uuid.UUID(parent)))
    unseen = await wiki_creating.create_page(ctx, _args(work.private.id))  # no member there
    work.space.ai_policy = AiPolicy.NONE
    await work.bench.session.flush()
    closed = await wiki_creating.create_page(ctx, _args(work.space.id))
    assert [r.text for r in (below, unseen, closed)] == [NOT_FOUND] * 3
    assert await _made(work) is None


async def test_a_viewer_agent_creates_nothing(work: Work) -> None:
    await _direct(work)
    await work.bench.join(work.space, SpaceRole.VIEWER)
    ctx = await tool_context(work.bench)
    assert (await wiki_creating.create_page(ctx, _args(work.space.id))).text == NOT_FOUND


async def test_below_a_draft_it_stays_a_draft(work: Work) -> None:
    await _direct(work)
    parent = await new_page(work.admin, work.space.id, "Entwurf", content_md="a")
    ctx = await tool_context(work.bench)
    result = await wiki_creating.create_page(ctx, _args(work.space.id, uuid.UUID(parent["id"])))
    page = await _made(work)
    assert page is not None and page.status == PageStatus.DRAFT and "a draft" in result.text


async def test_nothing_read_elsewhere_goes_into_it(work: Work) -> None:
    await _direct(work)
    ctx = await tool_context(work.bench)
    await work.bench.join(work.private, SpaceRole.VIEWER)
    ctx.reads.spaces.add(work.private.id)
    admin = work.bench.people.users["admin"]
    await SpaceRepository(work.bench.session).remove_member(
        work.private.id, Principal.user(admin.id)
    )
    assert (await wiki_creating.create_page(ctx, _args(work.space.id))).text == LEAKS
