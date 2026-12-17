"""`/admin/system` answers a value only for what the answering process reads (review
RM-1, RM-4, RM-6): a setting another service reads (the worker, the backup service,
the migration) is named with its reader and no value; the backup directory shows
whether it is there; an address whose port does not read is "set", never a 500."""

from pathlib import Path

import pytest
from httpx import AsyncClient
from pydantic import SecretStr

from app.core.config import Settings
from app.modules.system_info.listing import READERS, SHOWN, Reader, Show
from app.modules.system_info.schemas import SettingOut
from app.modules.system_info.service import system_info


def _shown(settings: Settings) -> dict[str, SettingOut]:
    return {s.name: s for g in system_info(settings).groups for s in g.settings}


def test_every_reader_names_a_shown_setting() -> None:
    assert set(READERS) <= set(SHOWN)
    assert READERS["HERD_MAIL_POLL_MINUTES"] is Reader.WORKER
    assert READERS["HERD_BACKUP_OFFSITE_REPOSITORY"] is Reader.BACKUP
    assert READERS["HERD_MIGRATE_DATABASE_URL"] is Reader.MIGRATE
    assert "HERD_BACKUP_SCHEDULE" not in READERS, "the API is given the plan to show it"


def test_an_api_process_names_the_worker_for_what_only_the_worker_reads() -> None:
    shown = _shown(Settings(role="api", mail_poll_minutes=7))
    poll = shown["HERD_MAIL_POLL_MINUTES"]
    assert (poll.shown, poll.value, poll.default, poll.reader) == (
        "elsewhere",
        None,
        False,
        "worker",
    )
    assert shown["HERD_MAIL_MAX_BYTES"].shown == "value"
    assert shown["HERD_MAIL_MAX_BYTES"].reader == "api"
    for name, reader in READERS.items():
        assert shown[name].shown == "elsewhere", name
        assert shown[name].reader == reader.value, name


def test_role_all_reads_the_workers_and_the_migrations_settings_itself() -> None:
    shown = _shown(Settings(role="all", mail_poll_minutes=7, database_runtime_role="herd_app"))
    assert shown["HERD_MAIL_POLL_MINUTES"].shown == "value"
    assert shown["HERD_MAIL_POLL_MINUTES"].value == 7
    assert shown["HERD_DATABASE_RUNTIME_ROLE"].shown == "set"


def test_the_offsite_copy_is_the_backup_services_alone() -> None:
    settings = Settings(
        role="all",
        backup_offsite_repository="s3:https://store.example/bucket",
        backup_offsite_password=SecretStr("offsite-password-value"),
    )
    shown = _shown(settings)
    for name in ("HERD_BACKUP_OFFSITE_REPOSITORY", "HERD_BACKUP_OFFSITE_PASSWORD"):
        assert shown[name].shown == "elsewhere", name
        assert shown[name].reader == "backup"
        assert shown[name].default is False


def test_the_backup_directory_shows_whether_it_is_there(tmp_path: Path) -> None:
    there = _shown(Settings(backup_dir=tmp_path))["HERD_BACKUP_DIR"]
    assert (there.shown, there.value, there.default) == ("present", None, False)
    missing = _shown(Settings(backup_dir=tmp_path / "not-mounted"))["HERD_BACKUP_DIR"]
    assert missing.shown == "absent"
    default = _shown(Settings())["HERD_BACKUP_DIR"]
    assert default.default is True
    assert default.shown == ("present" if Path("/backups").is_dir() else "absent")


@pytest.mark.parametrize(
    ("field", "value"),
    [("public_url", "https://wiki.example:99999"), ("s3_endpoint", "https://s3.example:port")],
)
def test_an_address_whose_port_does_not_read_is_set(field: str, value: str) -> None:
    settings = Settings(**{field: value})  # type: ignore[arg-type]
    name = f"HERD_{field.upper()}"
    shown = _shown(settings)[name]
    assert (shown.shown, shown.value) == ("set", None)
    assert Show.ORIGIN is SHOWN[name]


async def test_the_route_answers_an_unreadable_port(owner: AsyncClient) -> None:
    from fastapi import FastAPI

    from app.core.config import get_settings
    from tests.test_system_info import _app

    app: FastAPI = _app(owner)
    app.dependency_overrides[get_settings] = lambda: Settings(public_url="https://h:99999")
    try:
        response = await owner.get("/api/admin/system")
    finally:
        app.dependency_overrides.pop(get_settings)
    assert response.status_code == 200, response.text
