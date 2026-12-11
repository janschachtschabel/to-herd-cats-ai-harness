"""Linked calendars (plan M10 task 13c): a person's own accounts, their remote
calendars and links, and the conflicts kept for her (`conflicts.py`). Routes that ask
the provider commit the request's transaction first (`LinkService.between`)."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Query, Response

from app.core.clock import SYSTEM_CLOCK
from app.core.pagination import Page, PageParams
from app.modules.auth.deps import ActorDep, AuthDep, SessionDep
from app.modules.calendars.sync.account_repository import ListedLink
from app.modules.calendars.sync.account_view import account_out, accounts_out
from app.modules.calendars.sync.accounts import AccountService
from app.modules.calendars.sync.apps import list_apps
from app.modules.calendars.sync.conflicts import ConflictService
from app.modules.calendars.sync.copy_target import set_copy_target
from app.modules.calendars.sync.links import LinkService, Remote
from app.modules.calendars.sync.pausing import set_paused
from app.modules.calendars.sync.schemas import (
    AccessIn,
    AccountCreate,
    AccountOut,
    AccountUpdate,
    CalDavDiscoveryIn,
    CalDavDiscoveryOut,
    CalendarAppOut,
    ConflictOut,
    CopyTargetIn,
    LinkCreate,
    LinkModeIn,
    LinkOut,
    RemoteCalendarOut,
)
from app.modules.oauth.schemas import AuthorizeOut

accounts = APIRouter(prefix="/calendar/accounts", tags=["calendar sync"])
links = APIRouter(prefix="/calendar/links", tags=["calendar sync"])
conflicts = APIRouter(prefix="/calendar/conflicts", tags=["calendar sync"])
apps = APIRouter(prefix="/calendar/apps", tags=["calendar sync"])

KeepEvents = Annotated[bool, Query()]


def _link(listed: ListedLink) -> LinkOut:
    link = listed.link
    return LinkOut(
        id=link.id,
        account_id=link.account_id,
        calendar_id=link.calendar_id,
        remote_id=link.remote_id,
        mode=link.mode,
        state=link.state,
        held_back=listed.held_back,
        version=link.version,
    )


def _remote(found: Remote) -> RemoteCalendarOut:
    c = found.calendar
    return RemoteCalendarOut(
        remote_id=c.remote_id,
        name=c.name,
        writable=c.writable,
        time_zone=c.time_zone,
        link_id=found.link_id,
    )


def _links(session: SessionDep) -> LinkService:
    return LinkService(session, between=session.commit)


@accounts.get("", response_model=Page[AccountOut])
async def list_accounts(
    params: Annotated[PageParams, Query()], actor: ActorDep, session: SessionDep
) -> Page[AccountOut]:
    """My accounts at calendar providers."""
    page = await AccountService(session).list(actor, params)
    return Page[AccountOut](
        items=await accounts_out(session, actor, page.items), next_cursor=page.next_cursor
    )


@apps.get("", response_model=Page[CalendarAppOut])
async def list_calendar_apps(
    params: Annotated[PageParams, Query()], actor: ActorDep, session: SessionDep
) -> Page[CalendarAppOut]:
    """The organisation's calendar apps to connect a Google account through
    (`calendar.sync`): id and name only."""
    page = await list_apps(session, actor, params)
    return Page[CalendarAppOut](
        items=[CalendarAppOut.model_validate(a) for a in page.items], next_cursor=page.next_cursor
    )


@accounts.post("", response_model=AccountOut, status_code=201)
async def connect_account(body: AccountCreate, actor: ActorDep, session: SessionDep) -> AccountOut:
    service = AccountService(session, between=session.commit)
    return await account_out(session, actor, await service.connect(actor, body))


@accounts.post("/caldav/discovery", response_model=CalDavDiscoveryOut)
async def discover_caldav(
    body: CalDavDiscoveryIn, actor: ActorDep, session: SessionDep
) -> CalDavDiscoveryOut:
    """Where a CalDAV address leads (`/.well-known/caldav`, asked without credentials):
    the origin to show and confirm before connecting. Nothing is stored."""
    found = await AccountService(session, between=session.commit).discover(actor, body.url)
    return CalDavDiscoveryOut(origin=found.origin, redirects=found.redirects)


@accounts.get("/{account_id}", response_model=AccountOut)
async def get_account(account_id: uuid.UUID, actor: ActorDep, session: SessionDep) -> AccountOut:
    return await account_out(session, actor, await AccountService(session).own(actor, account_id))


@accounts.put("/{account_id}", response_model=AccountOut)
async def pause_account(
    account_id: uuid.UUID, body: AccountUpdate, actor: ActorDep, session: SessionDep
) -> AccountOut:
    """My own pause: `paused` true until I resume it, false resumes it."""
    account = await set_paused(
        session, actor, account_id, paused=body.paused, version=body.version, clock=SYSTEM_CLOCK
    )
    return await account_out(session, actor, account)


@accounts.delete("/{account_id}", status_code=204)
async def disconnect_account(
    account_id: uuid.UUID, actor: ActorDep, session: SessionDep, keep_events: KeepEvents = True
) -> Response:
    """Its links let go (`keep_events`: their calendars stay as local calendars of my
    personal space; false: their events go and the calendars are archived), its
    access deleted (revoked at the provider), its conflicts with it."""
    service = AccountService(session, between=session.commit)
    await service.disconnect(actor, account_id, keep_events=keep_events)
    return Response(status_code=204)


@accounts.post("/{account_id}/authorize", response_model=AuthorizeOut)
async def authorize_account(
    account_id: uuid.UUID, ctx: AuthDep, actor: ActorDep, session: SessionDep
) -> AuthorizeOut:
    """Google: where the browser goes for my consent (also to connect again); it comes
    back to `/calendar/accounts`."""
    url = await AccountService(session).authorize(actor, account_id, ctx.session_id)
    return AuthorizeOut(authorization_url=url)


@accounts.put("/{account_id}/access", response_model=AccountOut)
async def set_account_access(
    account_id: uuid.UUID, body: AccessIn, actor: ActorDep, session: SessionDep
) -> AccountOut:
    account = await AccountService(session).set_access(actor, account_id, body)
    return await account_out(session, actor, account)


@accounts.put("/{account_id}/copy-target", response_model=AccountOut)
async def set_account_copy_target(
    account_id: uuid.UUID, body: CopyTargetIn, actor: ActorDep, session: SessionDep
) -> AccountOut:
    """Where copies of the events I organise or am invited to go (a `two_way` link of
    this account), or null for none."""
    account = await set_copy_target(
        session, actor, account_id, body.link_id, version=body.version, clock=SYSTEM_CLOCK
    )
    return await account_out(session, actor, account)


@accounts.post("/{account_id}/sync", response_model=AccountOut, status_code=202)
async def sync_account_now(
    account_id: uuid.UUID, actor: ActorDep, session: SessionDep
) -> AccountOut:
    """Due at once: the worker syncs it in its next round."""
    account = await AccountService(session).sync_now(actor, account_id)
    return await account_out(session, actor, account)


@accounts.get("/{account_id}/remote-calendars", response_model=Page[RemoteCalendarOut])
async def list_remote_calendars(
    account_id: uuid.UUID,
    params: Annotated[PageParams, Query()],
    actor: ActorDep,
    session: SessionDep,
) -> Page[RemoteCalendarOut]:
    """The account's calendars at its provider, asked now."""
    page = await _links(session).remote_calendars(actor, account_id, params)
    return Page[RemoteCalendarOut](
        items=[_remote(r) for r in page.items], next_cursor=page.next_cursor
    )


@accounts.get("/{account_id}/links", response_model=Page[LinkOut])
async def list_links(
    account_id: uuid.UUID,
    params: Annotated[PageParams, Query()],
    actor: ActorDep,
    session: SessionDep,
) -> Page[LinkOut]:
    page = await _links(session).links(actor, account_id, params)
    return Page[LinkOut](items=[_link(i) for i in page.items], next_cursor=page.next_cursor)


@accounts.post("/{account_id}/links", response_model=LinkOut, status_code=201)
async def link_calendar(
    account_id: uuid.UUID, body: LinkCreate, actor: ActorDep, session: SessionDep
) -> LinkOut:
    service = _links(session)
    made = await service.link(actor, account_id, body.remote_id, body.mode)
    return _link(await service.get(actor, made.id))


@links.patch("/{link_id}", response_model=LinkOut)
async def set_link_mode(
    link_id: uuid.UUID, body: LinkModeIn, actor: ActorDep, session: SessionDep
) -> LinkOut:
    service = _links(session)
    await service.set_mode(actor, link_id, body.mode, body.version)
    return _link(await service.get(actor, link_id))


@links.delete("/{link_id}", status_code=204)
async def unlink_calendar(
    link_id: uuid.UUID, actor: ActorDep, session: SessionDep, keep_events: KeepEvents = True
) -> Response:
    """The link goes; its calendar stays a local one (`keep_events`) or goes with its
    events."""
    await _links(session).unlink(actor, link_id, keep_events=keep_events)
    return Response(status_code=204)


@conflicts.get("", response_model=Page[ConflictOut])
async def list_conflicts(
    params: Annotated[PageParams, Query()], actor: ActorDep, session: SessionDep
) -> Page[ConflictOut]:
    """The local versions kept for me, newest first (30 days), read-only."""
    page = await ConflictService(session).list(actor, params)
    return Page[ConflictOut](
        items=[ConflictOut.of(c) for c in page.items], next_cursor=page.next_cursor
    )


@conflicts.get("/{conflict_id}", response_model=ConflictOut)
async def get_conflict(conflict_id: uuid.UUID, actor: ActorDep, session: SessionDep) -> ConflictOut:
    return ConflictOut.of(await ConflictService(session).get(actor, conflict_id))


@conflicts.delete("/{conflict_id}", status_code=204)
async def dismiss_conflict(
    conflict_id: uuid.UUID, actor: ActorDep, session: SessionDep
) -> Response:
    """Done with it: the kept version goes."""
    await ConflictService(session).dismiss(actor, conflict_id)
    return Response(status_code=204)
