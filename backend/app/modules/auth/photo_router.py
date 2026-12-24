"""The caller's own picture (`/api/auth/me/photo`), as the team sees it. Setting it takes
the raw JPEG as the request body, at most 256 KiB; the browser has cut it by then."""

from typing import Annotated

from fastapi import APIRouter, Query, Request

from app.core import virus_scan
from app.core.uploads import spool
from app.modules.auth.context import AuthContext
from app.modules.auth.deps import ActorDep, AuthDep, SessionDep, SettingsDep
from app.modules.auth.me import me_out
from app.modules.auth.schemas import MeOut
from app.modules.auth.write_limits import UPLOAD
from app.modules.users import photo
from app.modules.users.profile import ProfileService

router = APIRouter(prefix="/auth/me/photo", tags=["auth"])

VersionDep = Annotated[int, Query(description="the person's `version` the client read")]
_JPEG_BODY = {
    "requestBody": {
        "required": True,
        "content": {"image/jpeg": {"schema": {"type": "string", "format": "binary"}}},
    }
}


@router.put("", response_model=MeOut, openapi_extra=_JPEG_BODY, dependencies=UPLOAD)
async def set_my_photo(
    version: VersionDep,
    request: Request,
    actor: ActorDep,
    ctx: AuthDep,
    session: SessionDep,
    settings: SettingsDep,
) -> MeOut:
    """A JPEG of at most 512 pixels a side (415 `users.photo_type`, 422
    `users.photo_too_large`); its metadata are dropped."""
    await session.commit()  # nothing held while the body arrives
    with await spool(request.stream(), photo.PHOTO_MAX_BYTES, code="users.photo_bytes") as body:
        await virus_scan.scan(settings, body.chunks())
        data = photo.clean(b"".join([chunk async for chunk in body.chunks()]))
    user = await ProfileService(session).set_photo(actor, data, version)
    return await me_out(AuthContext(user=user, session_id=ctx.session_id), session, settings)


@router.delete("", response_model=MeOut)
async def remove_my_photo(
    version: VersionDep,
    actor: ActorDep,
    ctx: AuthDep,
    session: SessionDep,
    settings: SettingsDep,
) -> MeOut:
    user = await ProfileService(session).set_photo(actor, None, version)
    return await me_out(AuthContext(user=user, session_id=ctx.session_id), session, settings)
