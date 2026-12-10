"""The template of a Google calendar app (plan M10 task 14, decision 18): an OAuth client
of purpose `calendar` with Google's endpoints, its issuer and the two scopes the sync
needs, so the administration names only the app's id and secret
(`POST /api/admin/calendar/oauth-clients/google`).

- Scopes: `calendar.events` (read and write events of her calendars) and
  `calendar.calendarlist.readonly` (the list of her calendars and the primary one's id,
  `GoogleProvider.identity`); nothing more (no `openid`, no address).
- The purpose's extra parameters (`connectors/purposes.Rule.extra_authorization`) ask
  `access_type=offline` and `prompt=consent`: Google gives a refresh token only then.
- The callback to register at Google is the app's own (`callback_url`, in the answer).
"""

from pydantic import BaseModel, ConfigDict

from app.core.google_oauth import (
    AUTHORIZATION_ENDPOINT,
    ISSUER,
    REVOCATION_ENDPOINT,
    TOKEN_ENDPOINT,
)
from app.modules.ai.schemas import SecretIn
from app.modules.oauth.schemas import ClientCreate, ClientId, Name

__all__ = [
    "AUTHORIZATION_ENDPOINT",
    "ISSUER",
    "REVOCATION_ENDPOINT",
    "SCOPES",
    "TOKEN_ENDPOINT",
    "GooglePresetIn",
    "client_create",
]
SCOPES = (
    "https://www.googleapis.com/auth/calendar.events",
    "https://www.googleapis.com/auth/calendar.calendarlist.readonly",
)


class GooglePresetIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: Name
    client_id: ClientId
    client_secret: SecretIn


def client_create(body: GooglePresetIn) -> ClientCreate:
    return ClientCreate(
        name=body.name,
        authorization_endpoint=AUTHORIZATION_ENDPOINT,
        token_endpoint=TOKEN_ENDPOINT,
        revocation_endpoint=REVOCATION_ENDPOINT,
        client_id=body.client_id,
        client_secret=body.client_secret,
        scopes=" ".join(SCOPES),
        issuer=ISSUER,
    )
