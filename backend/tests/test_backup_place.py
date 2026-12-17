"""`backups/place.backup_possible` (review RM-3): a backup can be made only where
HERD_BACKUP_DIR is a directory this process can write into."""

import os
from pathlib import Path

import pytest

from app.core.config import Settings
from app.modules.backups import place


def test_a_writable_directory_is_a_place(tmp_path: Path) -> None:
    assert place.backup_possible(Settings(backup_dir=tmp_path)) is True


def test_a_missing_directory_or_a_file_is_none(tmp_path: Path) -> None:
    assert place.backup_possible(Settings(backup_dir=tmp_path / "missing")) is False
    file = tmp_path / "a-file"
    file.write_text("x")
    assert place.backup_possible(Settings(backup_dir=file)) is False


def test_an_unwritable_directory_is_none(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """As root `chmod` decides nothing, so the access check itself is refused."""
    asked: list[int] = []

    def refused(path: object, mode: int) -> bool:
        asked.append(mode)
        return False

    monkeypatch.setattr(place.os, "access", refused)
    assert place.backup_possible(Settings(backup_dir=tmp_path)) is False
    assert asked == [os.W_OK | os.X_OK]


def test_an_empty_setting_is_the_default_not_the_working_directory(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("HERD_BACKUP_DIR", "")
    assert Settings().backup_dir == Path("/backups")
