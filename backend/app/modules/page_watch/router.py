"""Watching a page: one's own alone."""

import uuid

from fastapi import APIRouter, Response

from app.modules.auth.deps import ActorDep, SessionDep
from app.modules.page_watch.schemas import PageWatchIn, PageWatchOut
from app.modules.page_watch.service import PageWatchService

page_watch = APIRouter(prefix="/pages/{page_id}/watch", tags=["pages"])


@page_watch.get("", response_model=PageWatchOut)
async def get_watch(page_id: uuid.UUID, actor: ActorDep, session: SessionDep) -> PageWatchOut:
    return PageWatchOut.model_validate(await PageWatchService(session, actor).state(page_id))


@page_watch.put("", status_code=204)
async def watch_page(
    page_id: uuid.UUID, body: PageWatchIn, actor: ActorDep, session: SessionDep
) -> Response:
    await PageWatchService(session, actor).watch(page_id, with_children=body.with_children)
    return Response(status_code=204)


@page_watch.delete("", status_code=204)
async def stop_watching(page_id: uuid.UUID, actor: ActorDep, session: SessionDep) -> Response:
    await PageWatchService(session, actor).stop(page_id)
    return Response(status_code=204)
