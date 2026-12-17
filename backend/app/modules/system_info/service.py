"""What the operator configured, read from the process's settings (plan Schlusspaket
decision 15): pure, no SQL, no audit. Only `listing.SHOWN` names are answered, and a
`SET_ONLY` one never with its value (invariant S6)."""

from pathlib import Path
from urllib.parse import urlsplit

from pydantic import SecretStr
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.access import Action, Actor, can
from app.core.config import Settings
from app.core.errors import NotFound
from app.modules.system_info.listing import GROUPS, SHOWN, Show, field_name
from app.modules.system_info.schemas import SettingGroupOut, SettingOut, SystemInfoOut
from app.version import app_version

Plain = str | int | float | bool | None


async def require_reader(session: AsyncSession, actor: Actor) -> None:
    """Owners and admins (`audit.read`); anyone else learns nothing (404)."""
    if not await can(session, actor, Action.AUDIT_READ):
        raise NotFound(code="system.not_found")


def _is_set(value: object) -> bool:
    if isinstance(value, SecretStr):
        value = value.get_secret_value()
    return value is not None and value != ""


def _origin(value: object) -> str | None:
    if not isinstance(value, str) or not value:
        return None
    url = urlsplit(value)
    if not url.scheme or not url.hostname:
        return None
    host = f"[{url.hostname}]" if ":" in url.hostname else url.hostname
    port = f":{url.port}" if url.port is not None else ""
    return f"{url.scheme}://{host}{port}"


def _plain(value: object) -> Plain:
    if isinstance(value, Path):
        return str(value)
    if isinstance(value, str | int | float | bool) or value is None:
        return value
    return str(value)


def _setting(settings: Settings, name: str, show: Show) -> SettingOut:
    field = field_name(name)
    value = getattr(settings, field)
    default = Settings.model_fields[field].get_default(call_default_factory=True)
    is_default = _plain(value) == _plain(default) if show is Show.VALUE else not _is_set(value)
    if show is Show.SET_ONLY:
        return SettingOut(
            name=name, value=None, shown="set" if _is_set(value) else "unset", default=is_default
        )
    shown_value = _origin(value) if show is Show.ORIGIN else _plain(value)
    if shown_value is None or shown_value == "":
        return SettingOut(name=name, value=None, shown="unset", default=is_default)
    return SettingOut(name=name, value=shown_value, shown="value", default=is_default)


def system_info(settings: Settings) -> SystemInfoOut:
    return SystemInfoOut(
        version=app_version(),
        groups=[
            SettingGroupOut(key=key, settings=[_setting(settings, n, SHOWN[n]) for n in names])
            for key, names in GROUPS
        ],
    )
