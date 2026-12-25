"""The Google app the copies go through: the owner gives the client of her Google Cloud
project, everything else is Google's own (`core/google_oauth.py`) and one scope,
`drive.file`: the app sees only the files it made itself."""

from app.core.google_oauth import (
    AUTHORIZATION_ENDPOINT,
    ISSUER,
    REVOCATION_ENDPOINT,
    TOKEN_ENDPOINT,
)
from app.modules.ai.schemas import SecretIn
from app.modules.backup_drive.client import SCOPE
from app.modules.backup_drive.schemas import AppIn
from app.modules.oauth.schemas import ClientCreate

APP_NAME = "Google Drive (Backup)"


def client_create(body: AppIn) -> ClientCreate:
    return ClientCreate(
        name=APP_NAME,
        authorization_endpoint=AUTHORIZATION_ENDPOINT,
        token_endpoint=TOKEN_ENDPOINT,
        revocation_endpoint=REVOCATION_ENDPOINT,
        client_id=body.client_id,
        client_secret=SecretIn(value=body.client_secret),
        scopes=SCOPE,
        issuer=ISSUER,
    )
