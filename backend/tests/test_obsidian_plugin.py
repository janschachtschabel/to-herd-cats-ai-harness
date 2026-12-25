"""The Obsidian plugin's download (spec 2026-12-25-obsidian)."""

import io
import json
import zipfile
from pathlib import Path

import pytest

from app.core.config import get_settings
from app.modules.obsidian.plugin import PLUGIN_ID
from tests.factories_obsidian import Connected, code_of, connected

__all__ = ["connected"]

SOURCE = Path(__file__).parents[2] / "frontend" / "obsidian"


async def test_the_plugin_comes_as_the_folder_obsidian_wants(
    connected: Connected, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    (tmp_path / "obsidian").mkdir()
    (tmp_path / "obsidian" / "main.js").write_text("code")
    (tmp_path / "obsidian" / "manifest.json").write_bytes((SOURCE / "manifest.json").read_bytes())
    monkeypatch.setattr(get_settings(), "static_dir", tmp_path)
    r = await connected.person.get("/api/obsidian/plugin")
    assert r.status_code == 200 and r.headers["Content-Type"] == "application/zip"
    with zipfile.ZipFile(io.BytesIO(r.content)) as archive:
        assert archive.namelist() == [f"{PLUGIN_ID}/main.js", f"{PLUGIN_ID}/manifest.json"]
        manifest = json.loads(archive.read(f"{PLUGIN_ID}/manifest.json"))
    assert manifest["id"] == PLUGIN_ID


async def test_without_a_built_plugin_there_is_none(
    connected: Connected, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(get_settings(), "static_dir", tmp_path)
    r = await connected.person.get("/api/obsidian/plugin")
    assert code_of(r) == (404, "obsidian.plugin_missing")
