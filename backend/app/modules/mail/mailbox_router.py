"""Mailboxes (plan M11 task 11): a person's own and the team mailboxes she reads
(`/api/mailboxes`), connecting a space's (`/api/spaces/{id}/mailboxes`). Content
routes: `COUNTED` (`web/public.py`). The services end their transaction before a server
is asked (`session.commit`, I5)."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Query, Response

from app.core.pagination import Page, PageParams
from app.modules.auth.deps import ActorDep, AuthDep, SessionDep
from app.modules.mail.mailbox_changes import MailboxChanges
from app.modules.mail.mailbox_check import MailboxCheck
from app.modules.mail.mailboxes import MailboxService, Started
from app.modules.mail.schemas import (
    MailboxChangeIn,
    MailboxConnectedOut,
    MailboxConnectIn,
    MailboxOut,
    MailboxReconnectIn,
)

mailboxes = APIRouter(prefix="/mailboxes", tags=["mail"])
space_mailboxes = APIRouter(prefix="/spaces/{space_id}/mailboxes", tags=["mail"])


def _connected(started: Started) -> MailboxConnectedOut:
    return MailboxConnectedOut(
        mailbox=MailboxOut.of(started.mailbox), authorization_url=started.authorization_url
    )


@mailboxes.get("", response_model=Page[MailboxOut])
async def list_mailboxes(
    params: Annotated[PageParams, Query()], actor: ActorDep, session: SessionDep
) -> Page[MailboxOut]:
    """Mine and the team mailboxes of the spaces I belong to and read mail in."""
    page = await MailboxService(session).readable(actor, params)
    return Page[MailboxOut](
        items=[MailboxOut.of(b) for b in page.items], next_cursor=page.next_cursor
    )


@mailboxes.post("", response_model=MailboxConnectedOut, status_code=201)
async def connect_my_mailbox(
    body: MailboxConnectIn, ctx: AuthDep, actor: ActorDep, session: SessionDep
) -> MailboxConnectedOut:
    started = await MailboxService(session).connect(actor, ctx.session_id, body)
    return _connected(started)


@space_mailboxes.post("", response_model=MailboxConnectedOut, status_code=201)
async def connect_space_mailbox(
    space_id: uuid.UUID,
    body: MailboxConnectIn,
    ctx: AuthDep,
    actor: ActorDep,
    session: SessionDep,
) -> MailboxConnectedOut:
    started = await MailboxService(session).connect(actor, ctx.session_id, body, space_id=space_id)
    return _connected(started)


@mailboxes.patch("/{mailbox_id}", response_model=MailboxOut)
async def change_mailbox(
    mailbox_id: uuid.UUID, body: MailboxChangeIn, actor: ActorDep, session: SessionDep
) -> MailboxOut:
    return MailboxOut.of(await MailboxChanges(session).update(actor, mailbox_id, body))


@mailboxes.delete("/{mailbox_id}", status_code=204)
async def disconnect_mailbox(
    mailbox_id: uuid.UUID,
    version: Annotated[int, Query()],
    actor: ActorDep,
    session: SessionDep,
) -> Response:
    """Gone (a Gmail one revoked at Google first); nothing of its mail was stored."""
    await MailboxService(session).disconnect(actor, mailbox_id, version)
    return Response(status_code=204)


@mailboxes.post("/{mailbox_id}/check", response_model=MailboxOut)
async def check_mailbox(mailbox_id: uuid.UUID, actor: ActorDep, session: SessionDep) -> MailboxOut:
    """ "Prüfen": the servers asked with the stored access; the outcome is the state."""
    return MailboxOut.of(await MailboxCheck(session).check(actor, mailbox_id))


@mailboxes.post("/{mailbox_id}/reconnect", response_model=MailboxConnectedOut)
async def reconnect_mailbox(
    mailbox_id: uuid.UUID,
    body: MailboxReconnectIn,
    ctx: AuthDep,
    actor: ActorDep,
    session: SessionDep,
) -> MailboxConnectedOut:
    started = await MailboxChanges(session).reconnect(actor, ctx.session_id, mailbox_id, body)
    return _connected(started)
