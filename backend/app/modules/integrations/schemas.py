"""The organisation's integration switches as the API takes and shows them."""

from pydantic import BaseModel, ConfigDict, field_validator

from app.modules.integrations.service import FIELDS, IntegrationSettings


class IntegrationSettingsOut(BaseModel):
    drive_enabled: bool
    mail_enabled: bool
    obsidian_enabled: bool
    version: int

    @classmethod
    def of(cls, found: IntegrationSettings) -> "IntegrationSettingsOut":
        return cls(
            drive_enabled=found.drive_enabled,
            mail_enabled=found.mail_enabled,
            obsidian_enabled=found.obsidian_enabled,
            version=found.version,
        )


class IntegrationSettingsIn(BaseModel):
    """`drive_enabled`: whether people may connect Google Drive (`drive.connect`; set
    with `drive.manage`); `mail_enabled`: whether they may connect mailboxes
    (`mail.connect`; set with `mail.manage`); `obsidian_enabled`: whether they may connect
    an Obsidian vault with a space (`obsidian.connect`; set with `obsidian.manage`). Files and
    post of others reach the system either way. A switch left out stays as it is
    (none can be null)."""

    model_config = ConfigDict(extra="forbid")

    drive_enabled: bool | None = None
    mail_enabled: bool | None = None
    obsidian_enabled: bool | None = None
    version: int

    @field_validator("drive_enabled", "mail_enabled", "obsidian_enabled")
    @classmethod
    def _not_null(cls, value: object) -> object:
        if value is None:  # runs only for fields the client sent
            raise ValueError("cannot be null")
        return value

    def values(self) -> dict[str, bool]:
        return {name: getattr(self, name) for name in FIELDS if name in self.model_fields_set}
