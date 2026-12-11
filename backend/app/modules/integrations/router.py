"""`/api/admin/integration-settings`: the organisation's Drive and mail switches (plan
M11 decision 5). A setting, exempt from the write limit like every admin setting."""

from fastapi import APIRouter

from app.modules.auth.deps import ActorDep, SessionDep
from app.modules.integrations.schemas import IntegrationSettingsIn, IntegrationSettingsOut
from app.modules.integrations.service import IntegrationSettingsService

integration_settings = APIRouter(prefix="/admin/integration-settings", tags=["integrations"])


@integration_settings.get("", response_model=IntegrationSettingsOut)
async def get_integration_settings(actor: ActorDep, session: SessionDep) -> IntegrationSettingsOut:
    return IntegrationSettingsOut.of(await IntegrationSettingsService(session).get(actor))


@integration_settings.put("", response_model=IntegrationSettingsOut)
async def set_integration_settings(
    body: IntegrationSettingsIn, actor: ActorDep, session: SessionDep
) -> IntegrationSettingsOut:
    found = await IntegrationSettingsService(session).set(actor, body.values(), body.version)
    return IntegrationSettingsOut.of(found)
