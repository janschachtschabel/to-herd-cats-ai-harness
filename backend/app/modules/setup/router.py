"""The setup wizard's routes (plan Einrichtungsassistent, decision 9), before anyone
can sign in: `GET /api/setup/status` always answers 200 `{"open": …}` (the sign-in
page asks on every visit; a 404 would be a console error); both writes depend on
`setup_open`, which answers 404 `setup.not_found` before the body is validated once
the wizard is closed (FastAPI decodes the JSON before any dependency runs, so text
that is no JSON is 422 first, which tells nothing the status does not; review SB-2).
Exempt from the write limit (nobody is signed in; the failure limit counts wrong
codes); `csrf_guard` and maintenance hold as for all of `/api`."""

from fastapi import APIRouter, Depends, Request, Response, status

from app.core.errors import NotFound
from app.modules.auth.context import AuthContext
from app.modules.auth.deps import SessionDep, SettingsDep
from app.modules.auth.handover import hand_over
from app.modules.auth.me import me_out
from app.modules.auth.schemas import MeOut
from app.modules.auth.service import AuthService
from app.modules.setup.schemas import SetupCodeIn, SetupIn, SetupStatusOut
from app.modules.setup.service import SetupService


async def setup_open(session: SessionDep, settings: SettingsDep) -> None:
    if not await SetupService(session, settings).is_open():
        raise NotFound(code="setup.not_found")


status_router = APIRouter(prefix="/setup", tags=["setup"])
router = APIRouter(prefix="/setup", tags=["setup"], dependencies=[Depends(setup_open)])


def _address(request: Request) -> str | None:
    return request.client.host if request.client else None


@status_router.get("/status", response_model=SetupStatusOut)
async def setup_status(session: SessionDep, settings: SettingsDep) -> SetupStatusOut:
    return SetupStatusOut(open=await SetupService(session, settings).is_open())


@router.post("/code", status_code=status.HTTP_204_NO_CONTENT)
async def check_setup_code(
    body: SetupCodeIn, request: Request, session: SessionDep, settings: SettingsDep
) -> None:
    """204 when the code is right (the first step), 403 `setup.code_invalid`, 429
    `setup.limited`."""
    await SetupService(session, settings).check_code(body.code, _address(request))


@router.post("", response_model=MeOut, status_code=status.HTTP_201_CREATED)
async def complete_setup(
    body: SetupIn,
    request: Request,
    response: Response,
    session: SessionDep,
    settings: SettingsDep,
) -> MeOut:
    """The organisation, its first owner and her session (the cookie); the wizard is
    closed for good. 409 `setup.completed` when someone else finished first."""
    owner = await SetupService(session, settings).complete(body, _address(request))
    token = await AuthService(session, settings).open_session(owner)
    await hand_over(session, settings, request, response, token)
    return await me_out(AuthContext(user=owner), session, settings)
