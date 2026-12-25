"""The Obsidian plugin as people install it: a ZIP holding one folder for
`.obsidian/plugins/`, made from the files the frontend's build puts beside the app
(`frontend/obsidian`), so app and plugin are always of one release."""

import io
import zipfile
from pathlib import Path

from app.core.errors import NotFound

PLUGIN_ID = "to-herd-cats-sync"  # as in its manifest: Obsidian wants the folder named so
FILES = ("main.js", "manifest.json")
_WHEN = (2026, 1, 1, 0, 0, 0)  # the same files are the same archive


def archive(static_dir: Path | None) -> bytes:
    """404 `obsidian.plugin_missing` where this process serves no built frontend."""
    held = io.BytesIO()
    try:
        if static_dir is None:
            raise FileNotFoundError
        with zipfile.ZipFile(held, "w", zipfile.ZIP_DEFLATED) as made:
            for name in FILES:
                content = (static_dir / "obsidian" / name).read_bytes()
                made.writestr(
                    zipfile.ZipInfo(f"{PLUGIN_ID}/{name}", _WHEN), content, zipfile.ZIP_DEFLATED
                )
    except FileNotFoundError as error:
        raise NotFound(code="obsidian.plugin_missing") from error
    return held.getvalue()
