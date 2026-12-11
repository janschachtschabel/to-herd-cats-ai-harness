"""The administration's Drive connections (plan M11 decision 3, `drive.manage`): that
they exist (owner, label, state), never their content; disconnecting one revokes it
without reading it, audited `by_admin`. Content routes: `COUNTED`."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Query, Response

from app.core.pagination import Page, PageParams
from app.modules.auth.deps import ActorDep, SessionDep
from app.modules.drive.accounts import AccountService
from app.modules.drive.schemas import DriveAdminAccountOut

admin = APIRouter(prefix="/admin/drive-accounts", tags=["drive"])


@admin.get("", response_model=Page[DriveAdminAccountOut])
async def list_all_drive_accounts(
    params: Annotated[PageParams, Query()], actor: ActorDep, session: SessionDep
) -> Page[DriveAdminAccountOut]:
    page = await AccountService(session).admin_list(actor, params)
    return Page[DriveAdminAccountOut](
        items=[DriveAdminAccountOut.of(a) for a in page.items], next_cursor=page.next_cursor
    )


@admin.post("/{account_id}/disconnect", status_code=204)
async def admin_disconnect_drive_account(
    account_id: uuid.UUID, actor: ActorDep, session: SessionDep
) -> Response:
    await AccountService(session).admin_disconnect(actor, account_id)
    return Response(status_code=204)
