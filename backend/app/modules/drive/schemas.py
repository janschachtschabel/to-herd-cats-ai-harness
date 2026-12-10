"""Drive connections as the API takes and shows them (plan M11 task 3): the label,
whose it is, its state; never a token, a connector's secret or the Google account."""

import uuid
from typing import Annotated

from pydantic import BaseModel, ConfigDict, StringConstraints

from app.modules.drive.accounts import Started
from app.modules.drive.models import LABEL_MAX, DriveAccount

Label = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=LABEL_MAX)]


class DriveAccountOut(BaseModel):
    """`ownership`: `person` (her own: `space_id` null) or `space`. `state`: `active`,
    `needs_reconnect` (waiting for a consent, or Google refused the access:
    `last_code`, a code) or `paused` (`pause_code`: `switch_off`, the organisation's
    switch; `user_deactivated`)."""

    id: uuid.UUID
    label: str
    ownership: str
    space_id: uuid.UUID | None
    state: str
    pause_code: str | None
    last_code: str | None
    version: int

    @classmethod
    def of(cls, account: DriveAccount) -> "DriveAccountOut":
        return cls(
            id=account.id,
            label=account.label,
            ownership=account.ownership.value,
            space_id=account.space_id,
            state=account.shown_state.value,
            pause_code=account.pause_code,
            last_code=account.last_code,
            version=account.version,
        )


class DriveAdminAccountOut(DriveAccountOut):
    """The administration's view: also whose person it is (`owner_id`)."""

    owner_id: uuid.UUID | None

    @classmethod
    def of(cls, account: DriveAccount) -> "DriveAdminAccountOut":
        base = DriveAccountOut.of(account).model_dump()
        return cls(**base, owner_id=account.owner_id)


class DriveConnectIn(BaseModel):
    """`oauth_client_id`: one of the organisation's Drive apps."""

    model_config = ConfigDict(extra="forbid")

    oauth_client_id: uuid.UUID
    label: Label | None = None


class DriveRenameIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    label: Label
    version: int


class DriveReconnectIn(BaseModel):
    """`oauth_client_id`: needed only when the connection lost its access entirely (a
    moved or deleted app); otherwise the access it has asks again."""

    model_config = ConfigDict(extra="forbid")

    version: int
    oauth_client_id: uuid.UUID | None = None


class DriveStartedOut(BaseModel):
    """The connection, waiting for the consent at `authorization_url`."""

    account: DriveAccountOut
    authorization_url: str

    @classmethod
    def of(cls, started: Started) -> "DriveStartedOut":
        return cls(
            account=DriveAccountOut.of(started.account),
            authorization_url=started.authorization_url,
        )
