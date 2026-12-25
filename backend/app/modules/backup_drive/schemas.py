"""What the administration sees of the copies in Google Drive: names, figures and codes;
the recovery key only where an owner asks for it, a secret or token never."""

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, SecretStr

from app.modules.backup_drive.models import KEEP_MAX, MAX_REMOTE_ID_CHARS, Doing, DriveState
from app.modules.oauth.schemas import ClientId


class AppIn(BaseModel):
    """The client of the Google Cloud project; everything else is Google's own."""

    model_config = ConfigDict(extra="forbid")

    client_id: ClientId
    client_secret: SecretStr = Field(min_length=1, max_length=500)


class AppSecretIn(BaseModel):
    """The app's client secret anew; `version`: the app's."""

    model_config = ConfigDict(extra="forbid")

    client_secret: SecretStr = Field(min_length=1, max_length=500)
    version: int


class AppOut(BaseModel):
    """`callback_url`: what to register at Google as the redirect URI (None without a
    usable HERD_PUBLIC_URL)."""

    id: uuid.UUID
    client_id: str
    callback_url: str | None
    version: int


class CopyingOut(BaseModel):
    """The connection and the last copy. `state`: `needs_reconnect` until the consent
    and once Google refuses the access; `connected` False: no account, what was copied
    stays there. `doing`: what the worker is at (`done_bytes` of `total_bytes`).
    `last_code`, `fetch_code`: why the last copy or fetch failed (the next good copy
    clears the first, and the second where Google was the cause). `key_readable` False:
    HERD_SECRET_KEY is another one than when the key was made."""

    connected: bool
    state: DriveState
    keep: int
    key_id: str
    key_readable: bool
    key_saved_at: datetime | None
    archive: str | None
    copied_at: datetime | None
    copied_bytes: int | None
    doing: Doing | None
    done_bytes: int
    total_bytes: int
    next_at: datetime
    failures: int
    last_code: str | None
    fetch_name: str | None
    fetch_code: str | None
    version: int


class BackupDriveOut(BaseModel):
    """`problem`: why it cannot be set up here (a code), None when it can."""

    problem: str | None
    app: AppOut | None
    copying: CopyingOut | None


class ConsentOut(BaseModel):
    authorization_url: str


class SettingsIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    keep: int = Field(ge=1, le=KEEP_MAX)
    version: int


class VersionIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    version: int


class CopyOut(BaseModel):
    """`own_key`: this installation's recovery key opens it; else it must be typed."""

    id: str
    archive: str
    bytes: int
    created_at: datetime
    own_key: bool


class CopiesOut(BaseModel):
    items: list[CopyOut]


class FetchIn(BaseModel):
    """`key`: the recovery key, needed for a copy another installation made."""

    model_config = ConfigDict(extra="forbid")

    id: str = Field(min_length=1, max_length=MAX_REMOTE_ID_CHARS, pattern=r"^[A-Za-z0-9_-]+$")
    key: SecretStr | None = Field(default=None, max_length=200)


class KeyOut(BaseModel):
    key: str
