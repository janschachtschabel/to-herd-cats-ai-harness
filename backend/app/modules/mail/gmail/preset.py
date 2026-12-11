"""The template of a Gmail app (plan M11 task 10, as Drive's `drive/apps.py` and the
calendar's `sync/google/preset.py`): the administration names only the app's name,
client id and secret; Google's endpoints and issuer come from `core/google_oauth.py`
and the scopes are `gmail.readonly` and `gmail.send` (decision 11; no XOAUTH2 over
IMAP). The purpose adds `access_type=offline` and `prompt=consent`
(`connectors/rules.py`). The administration shows the app's callback to register at
Google (`ClientOut.callback_url`)."""

from pydantic import BaseModel, ConfigDict

from app.core.google_oauth import (
    AUTHORIZATION_ENDPOINT,
    ISSUER,
    REVOCATION_ENDPOINT,
    TOKEN_ENDPOINT,
)
from app.modules.ai.schemas import SecretIn
from app.modules.oauth.schemas import ClientCreate, ClientId, Name

SCOPES = "https://www.googleapis.com/auth/gmail.readonly https://www.googleapis.com/auth/gmail.send"


class MailGoogleAppIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: Name
    client_id: ClientId
    client_secret: SecretIn


def google_mail(body: MailGoogleAppIn) -> ClientCreate:
    return ClientCreate(
        name=body.name,
        authorization_endpoint=AUTHORIZATION_ENDPOINT,
        token_endpoint=TOKEN_ENDPOINT,
        revocation_endpoint=REVOCATION_ENDPOINT,
        client_id=body.client_id,
        client_secret=body.client_secret,
        scopes=SCOPES,
        issuer=ISSUER,
    )
