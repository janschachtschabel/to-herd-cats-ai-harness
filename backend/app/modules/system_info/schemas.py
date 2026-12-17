"""The answer of `GET /api/admin/system`."""

from typing import Literal

from pydantic import BaseModel


class SettingOut(BaseModel):
    name: str
    value: str | int | float | bool | None
    shown: Literal["value", "set", "unset"]
    default: bool


class SettingGroupOut(BaseModel):
    key: str
    settings: list[SettingOut]


class SystemInfoOut(BaseModel):
    version: str
    groups: list[SettingGroupOut]
