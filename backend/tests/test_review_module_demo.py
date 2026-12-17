"""Module review of the final package, RM-3: the demo's load asks whether a backup can
be made with `settings.backup_dir is not None`, but `Settings.backup_dir` is a `Path`
with the default `/backups` and can never be None (an empty HERD_BACKUP_DIR reads as
`.`). So `backup_possible` is true in every real installation, `demo.backup_required`
and the dialog's "no backup directory" texts can never occur, and where no backup
directory is there (the chart's default: the claim is ReadWriteOnce, so neither API
nor worker mounts `/backups`) every load first requests a backup that fails: the demo
cannot be loaded at all, a fresh installation included, though `docs/SICHERUNG.md`
says a fresh one loads without a backup then. Only tests reach the other branch, by
setting `backup_dir` to None."""

import os
from pathlib import Path
from typing import Any, cast

import pytest
from fastapi import FastAPI
from httpx import AsyncClient

from app.core.config import Settings, get_settings
from tests.factories_demo import Installation, installation

__all__ = ["installation"]


def _app(client: AsyncClient) -> FastAPI:
    return cast(FastAPI, cast(Any, client._transport).app)


async def _possible(owner: AsyncClient, settings: Settings) -> bool:
    _app(owner).dependency_overrides[get_settings] = lambda: settings
    try:
        response = await owner.get("/api/admin/demo")
    finally:
        _app(owner).dependency_overrides.pop(get_settings)
    assert response.status_code == 200, response.text
    return bool(response.json()["backup_possible"])


@pytest.mark.parametrize("value", [None, ""])
async def test_rm3_without_the_setting_no_backup_is_possible(
    installation: Installation,
    owner: AsyncClient,
    monkeypatch: pytest.MonkeyPatch,
    value: str | None,
) -> None:
    """HERD_BACKUP_DIR not set, or set empty: "ohne Sicherungsverzeichnis"."""
    if value is None:
        monkeypatch.delenv("HERD_BACKUP_DIR", raising=False)
    else:
        monkeypatch.setenv("HERD_BACKUP_DIR", value)
    settings = Settings()
    assert not os.path.exists("/backups"), "this machine has a /backups of its own"  # noqa: ASYNC240
    assert await _possible(owner, settings) is False


async def test_rm3_a_directory_that_is_not_there_is_no_backup_place(
    installation: Installation, owner: AsyncClient, tmp_path: Path
) -> None:
    """The chart's default: HERD_BACKUP_DIR names /backups, which no API or worker pod
    mounts."""
    settings = Settings(backup_dir=tmp_path / "not-mounted")
    assert await _possible(owner, settings) is False
