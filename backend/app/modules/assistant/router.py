"""`/api/assistant` (the AI chat of everyone with AI) and `/api/admin/assistant` (what it
may do; a setting, exempt from the write limit). Messages of a chat go through
`/api/conversations/{id}/messages` like any DM's."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Query

from app.core.pagination import Page, PageParams
from app.modules.assistant.chats import ChatService
from app.modules.assistant.schemas import (
    AssistantOut,
    AssistantSettingsIn,
    AssistantSettingsOut,
    ChatOut,
    ChatRename,
)
from app.modules.assistant.setup import SetupService
from app.modules.auth.deps import ActorDep, SessionDep

assistant = APIRouter(prefix="/assistant", tags=["assistant"])
assistant_settings = APIRouter(prefix="/admin/assistant", tags=["assistant"])


@assistant.get("", response_model=AssistantOut)
async def get_assistant(actor: ActorDep, session: SessionDep) -> AssistantOut:
    return AssistantOut.of(await ChatService(session).standing(actor))


@assistant.get("/chats", response_model=Page[ChatOut])
async def list_chats(
    params: Annotated[PageParams, Query()], actor: ActorDep, session: SessionDep
) -> Page[ChatOut]:
    page = await ChatService(session).list(actor, params)
    items = [ChatOut.of_entry(entry) for entry in page.items]
    return Page[ChatOut](items=items, next_cursor=page.next_cursor)


@assistant.post("/chats", response_model=ChatOut, status_code=201)
async def open_chat(actor: ActorDep, session: SessionDep) -> ChatOut:
    return ChatOut.of((await ChatService(session).open(actor)).conversation)


@assistant.patch("/chats/{chat_id}", response_model=ChatOut)
async def rename_chat(
    chat_id: uuid.UUID, body: ChatRename, actor: ActorDep, session: SessionDep
) -> ChatOut:
    chat = await ChatService(session).rename(actor, chat_id, body.title, body.version)
    return ChatOut.of(chat)


@assistant.delete("/chats/{chat_id}", status_code=204)
async def delete_chat(chat_id: uuid.UUID, actor: ActorDep, session: SessionDep) -> None:
    await ChatService(session).delete(actor, chat_id)


@assistant_settings.get("", response_model=AssistantSettingsOut)
async def get_settings(actor: ActorDep, session: SessionDep) -> AssistantSettingsOut:
    return AssistantSettingsOut.of(await SetupService(session).get(actor))


@assistant_settings.put("", response_model=AssistantSettingsOut)
async def set_settings(
    body: AssistantSettingsIn, actor: ActorDep, session: SessionDep
) -> AssistantSettingsOut:
    found = await SetupService(session).set(
        actor,
        enabled=body.enabled,
        name=body.name,
        instructions=body.instructions,
        areas=body.areas,
        version=body.version,
    )
    return AssistantSettingsOut.of(found)
