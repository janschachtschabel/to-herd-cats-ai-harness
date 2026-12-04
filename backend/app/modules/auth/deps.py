"""FastAPI dependencies: the database session, the caller, and the CSRF header check."""

from collections.abc import AsyncIterator
from typing import Annotated

from fastapi import Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.access import Actor, actor_for
from app.core.config import Settings, get_settings
from app.core.db import get_reading_session, get_session
from app.core.errors import Forbidden, Unauthorized
from app.core.logging import bind_request_fields, log_context
from app.modules.auth.context import AuthContext
from app.modules.auth.cookies import session_token
from app.modules.auth.service import AuthService

CSRF_HEADER = "x-requested-with"
CSRF_VALUE = "herd"
UNSAFE_METHODS = frozenset({"POST", "PUT", "PATCH", "DELETE"})
# Opening the live stream (`messaging/router_live.py`) is no use of the session (J7):
# an open tab must not keep an unattended session alive.
LIVE_STREAM_PATH = "/api/stream"
# The SPA marks the requests no person caused (a refetch after a live event or on an
# interval, sent when the tab saw no input for a while; `frontend/src/lib/attention.ts`)
# with this header; they are no use of the session either (R18-1). The mark only has to
# be honest in an honest browser, the case the idle limit is for.
UNATTENDED_HEADER = "x-herd-unattended"

# scope="function": the session's exit (commit or rollback) runs when the endpoint
# returns, before the response is sent. With the default scope it would run after the
# response, so a client could be told 201 for a write that is not yet visible, or that
# then fails to commit. Every route takes the session through SessionDep, so all
# requests share this boundary; dependencies that yield and need the session must use
# the same scope (FastAPI refuses the narrower one inside a wider one).
SessionDep = Annotated[AsyncSession, Depends(get_session, scope="function")]
# A session for a streamed answer, open until the response was sent (`get_reading_session`).
ReadingSessionDep = Annotated[AsyncSession, Depends(get_reading_session)]
SettingsDep = Annotated[Settings, Depends(get_settings)]


async def current_auth(
    request: Request, session: SessionDep, settings: SettingsDep
) -> AsyncIterator[AuthContext]:
    """The caller, from the session cookie; every log line of the request names them,
    the request line included. The request is a use of the session (J7), except the
    opening of the live stream and a request marked unattended, which only check it."""
    token = session_token(request, settings)
    if not token:
        raise Unauthorized(code="auth.required")
    unattended = request.headers.get(UNATTENDED_HEADER) == "1"
    use = request.url.path != LIVE_STREAM_PATH and not unattended
    ctx = await AuthService(session, settings).resolve(token, use=use, settle=True)
    if ctx is None:
        raise Unauthorized(code="auth.session_invalid")
    fields = {"org_id": str(ctx.org_id), "actor": str(ctx.principal)}
    bind_request_fields(**fields)
    with log_context(**fields):
        yield ctx


AuthDep = Annotated[AuthContext, Depends(current_auth, scope="function")]


async def current_actor(ctx: AuthDep, session: SessionDep) -> Actor:
    """The caller as the permission check sees them (with their groups)."""
    return await actor_for(session, ctx)


ActorDep = Annotated[Actor, Depends(current_actor)]


async def csrf_guard(request: Request) -> None:
    """Unsafe methods must carry the custom header; browsers never add it cross-site."""
    if request.method in UNSAFE_METHODS:
        if request.headers.get(CSRF_HEADER, "").lower() != CSRF_VALUE:
            raise Forbidden(code="auth.csrf")
