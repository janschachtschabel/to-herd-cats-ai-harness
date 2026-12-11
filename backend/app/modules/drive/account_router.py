"""Drive connections (plan M11 task 3): a person's own and those of the spaces she
belongs to (`/api/drive/accounts`), a space's (`/api/spaces/{id}/drive-account`).
Content routes: `COUNTED` (`web/public.py`)."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Query, Response

from app.core.pagination import Page, PageParams
from app.modules.auth.deps import ActorDep, AuthDep, SessionDep
from app.modules.drive.accounts import AccountService
from app.modules.drive.schemas import (
    DriveAccountOut,
    DriveConnectIn,
    DriveReconnectIn,
    DriveRenameIn,
    DriveStartedOut,
)

accounts = APIRouter(prefix="/drive/accounts", tags=["drive"])
space_account = APIRouter(prefix="/spaces/{space_id}/drive-account", tags=["drive"])


@accounts.get("", response_model=Page[DriveAccountOut])
async def list_drive_accounts(
    params: Annotated[PageParams, Query()], actor: ActorDep, session: SessionDep
) -> Page[DriveAccountOut]:
    """Mine and those of the spaces I belong to (never by admin power)."""
    page = await AccountService(session).list_mine(actor, params)
    return Page[DriveAccountOut](
        items=[DriveAccountOut.of(a) for a in page.items], next_cursor=page.next_cursor
    )


@accounts.post("", response_model=DriveStartedOut, status_code=201)
async def connect_my_drive(
    body: DriveConnectIn, ctx: AuthDep, actor: ActorDep, session: SessionDep
) -> DriveStartedOut:
    started = await AccountService(session).connect_personal(
        actor, ctx.session_id, body.oauth_client_id, body.label
    )
    return DriveStartedOut.of(started)


@accounts.patch("/{account_id}", response_model=DriveAccountOut)
async def rename_drive_account(
    account_id: uuid.UUID, body: DriveRenameIn, actor: ActorDep, session: SessionDep
) -> DriveAccountOut:
    found = await AccountService(session).rename(actor, account_id, body.label, body.version)
    return DriveAccountOut.of(found)


@accounts.delete("/{account_id}", status_code=204)
async def disconnect_drive_account(
    account_id: uuid.UUID,
    version: Annotated[int, Query()],
    actor: ActorDep,
    session: SessionDep,
) -> Response:
    """Revoked at Google and gone; links keep their titles."""
    await AccountService(session).disconnect(actor, account_id, version)
    return Response(status_code=204)


@accounts.post("/{account_id}/reconnect", response_model=DriveStartedOut)
async def reconnect_drive_account(
    account_id: uuid.UUID,
    body: DriveReconnectIn,
    ctx: AuthDep,
    actor: ActorDep,
    session: SessionDep,
) -> DriveStartedOut:
    started = await AccountService(session).reconnect(
        actor, ctx.session_id, account_id, body.version, body.oauth_client_id
    )
    return DriveStartedOut.of(started)


@space_account.get("", response_model=DriveAccountOut)
async def get_space_drive_account(
    space_id: uuid.UUID, actor: ActorDep, session: SessionDep
) -> DriveAccountOut:
    return DriveAccountOut.of(await AccountService(session).of_space(actor, space_id))


@space_account.post("", response_model=DriveStartedOut, status_code=201)
async def connect_space_drive(
    space_id: uuid.UUID,
    body: DriveConnectIn,
    ctx: AuthDep,
    actor: ActorDep,
    session: SessionDep,
) -> DriveStartedOut:
    started = await AccountService(session).connect_space(
        actor, ctx.session_id, space_id, body.oauth_client_id, body.label
    )
    return DriveStartedOut.of(started)
