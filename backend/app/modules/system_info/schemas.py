"""The answer of `GET /api/admin/system`."""

from typing import Literal

from pydantic import BaseModel


class SettingOut(BaseModel):
    name: str
    value: str | int | float | bool | None
    # `present`/`absent`: a directory there or not for this process; `elsewhere`: read
    # by another service (`reader`), no value (review RM-1, RM-4).
    shown: Literal["value", "set", "unset", "present", "absent", "elsewhere"]
    default: bool
    reader: Literal["api", "worker", "backup", "migrate", "convert"]


class SettingGroupOut(BaseModel):
    key: str
    settings: list[SettingOut]


class SystemInfoOut(BaseModel):
    version: str
    groups: list[SettingGroupOut]
