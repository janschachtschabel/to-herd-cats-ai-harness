"""What the operator configured, read from the process's settings (plan Schlusspaket
decision 15): no SQL, no audit. Only `listing.SHOWN` names are answered, and a
`SET_ONLY` one never with its value (invariant S6). A setting another service reads
(`listing.READERS`) is answered `elsewhere` with no value unless this process is that
service too (role `all`: the worker and the migration); the offsite copy is the backup
service's alone (review RM-1). The backup directory says whether it is there for this
process (`backups/place.py`, RM-4); an address whose port does not read is `set`
(RM-6)."""

from pathlib import Path
from urllib.parse import urlsplit

from pydantic import SecretStr
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.access import Action, Actor, can
from app.core.config import Settings
from app.core.errors import NotFound
from app.modules.backups.place import backup_possible
from app.modules.system_info.listing import GROUPS, READERS, SHOWN, Reader, Show, field_name
from app.modules.system_info.schemas import SettingGroupOut, SettingOut, SystemInfoOut
from app.version import app_version

Plain = str | int | float | bool | None
V, P = Show.VALUE, Show.PLACE


async def require_reader(session: AsyncSession, actor: Actor) -> None:
    """Owners and admins (`audit.read`); anyone else learns nothing (404)."""
    if not await can(session, actor, Action.AUDIT_READ):
        raise NotFound(code="system.not_found")


def _is_set(value: object) -> bool:
    if isinstance(value, SecretStr):
        value = value.get_secret_value()
    return value is not None and value != ""


class _Unreadable(Exception):
    """An address `Settings` took whose origin does not read (a port beyond 65535)."""


def _origin(value: object) -> str | None:
    if not isinstance(value, str) or not value:
        return None
    try:
        url = urlsplit(value)
        hostname, port_number = url.hostname, url.port
    except ValueError:
        raise _Unreadable() from None
    if not url.scheme or not hostname:
        return None
    host = f"[{hostname}]" if ":" in hostname else hostname
    port = f":{port_number}" if port_number is not None else ""
    return f"{url.scheme}://{host}{port}"


def _reads_here(reader: Reader, settings: Settings) -> bool:
    if reader is Reader.API:
        return True
    return settings.role == "all" and reader in (Reader.WORKER, Reader.MIGRATE)


def _plain(value: object) -> Plain:
    if isinstance(value, Path):
        return str(value)
    if isinstance(value, str | int | float | bool) or value is None:
        return value
    return str(value)


def _setting(settings: Settings, name: str, show: Show) -> SettingOut:
    field = field_name(name)
    reader = READERS.get(name, Reader.API)
    if not _reads_here(reader, settings):
        return SettingOut(name=name, value=None, shown="elsewhere", default=False, reader=reader)
    value = getattr(settings, field)
    default = Settings.model_fields[field].get_default(call_default_factory=True)
    is_default = _plain(value) == _plain(default) if show in (V, P) else not _is_set(value)

    def out(shown: str, shown_value: Plain = None) -> SettingOut:
        return SettingOut.model_validate(
            {
                "name": name,
                "value": shown_value,
                "shown": shown,
                "default": is_default,
                "reader": reader,
            }
        )

    if show is Show.PLACE:
        return out("present" if backup_possible(settings) else "absent")
    if show is Show.SET_ONLY:
        return out("set" if _is_set(value) else "unset")
    try:
        shown_value = _origin(value) if show is Show.ORIGIN else _plain(value)
    except _Unreadable:
        return out("set")
    if shown_value is None or shown_value == "":
        return out("unset")
    return out("value", shown_value)


def system_info(settings: Settings) -> SystemInfoOut:
    return SystemInfoOut(
        version=app_version(),
        groups=[
            SettingGroupOut(key=key, settings=[_setting(settings, n, SHOWN[n]) for n in names])
            for key, names in GROUPS
        ],
    )
