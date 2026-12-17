"""`GET /api/admin/system` (plan Schlusspaket Task 8): the operator's settings, read
only, for owners and admins (`audit.read`); anyone else 404 `system.not_found`. A read,
so neither counted nor audited."""

from fastapi import APIRouter

from app.modules.auth.deps import ActorDep, SessionDep, SettingsDep
from app.modules.system_info.schemas import SystemInfoOut
from app.modules.system_info.service import require_reader, system_info

router = APIRouter(prefix="/admin/system", tags=["system"])


@router.get("", response_model=SystemInfoOut)
async def get_system_info(
    actor: ActorDep, session: SessionDep, settings: SettingsDep
) -> SystemInfoOut:
    await require_reader(session, actor)
    return system_info(settings)
