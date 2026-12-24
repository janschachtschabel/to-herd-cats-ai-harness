"""Audit AU3-3: attachments and the connection pool."""

import asyncio
import io
import zipfile
from pathlib import Path
from typing import Any

import pytest

from app.core.models_base import utcnow
from app.core.storage import LocalStorage
from app.core.storage_tombstones import GRACE
from app.modules.wiki.attachments import AttachmentService
from app.worker.due import DueLoop
from tests.factories import login
from tests.real_db import MakeRealClient, RealDb
from tests.support.clock import SettableClock
from tests.test_wiki_attachment_commit import PNG, _files, _page_with


@pytest.mark.parametrize("way", ["download", "upload"])
async def test_au3_3_no_pooled_connection_waits_for_the_store(
    real_db: RealDb,
    make_real_client: MakeRealClient,
    monkeypatch: pytest.MonkeyPatch,
    data_dir: Path,
    way: str,
) -> None:
    owner = await make_real_client()
    await login(owner, real_db.owner_email)
    page, (attachment,) = await _page_with(owner, ("a.png", PNG))
    asked = asyncio.Event()

    async def silent(self: LocalStorage, *args: Any, **kwargs: Any) -> Any:
        asked.set()
        await asyncio.Event().wait()

    monkeypatch.setattr(LocalStorage, "open" if way == "download" else "put", silent)
    if way == "download":
        request = owner.get(attachment["url"])
    else:
        request = owner.post(
            f"/api/pages/{page['id']}/attachments",
            params={"filename": "b.png"},
            content=PNG + b"b",
            headers={"Content-Type": "application/octet-stream"},
        )
    task = asyncio.create_task(request)
    try:
        await asyncio.wait_for(asked.wait(), 10)
        pool: Any = real_db.database.engine.pool
        assert pool.checkedout() == 0
    finally:
        task.cancel()
        await asyncio.gather(task, return_exceptions=True)


def _zip(files: dict[str, bytes]) -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        for name, data in files.items():
            archive.writestr(name, data)
    return buffer.getvalue()


@pytest.mark.parametrize("way", ["export", "import"])
async def test_au3_3_no_pooled_connection_waits_for_an_exports_or_imports_files(
    real_db: RealDb,
    make_real_client: MakeRealClient,
    monkeypatch: pytest.MonkeyPatch,
    data_dir: Path,
    way: str,
) -> None:
    owner = await make_real_client()
    await login(owner, real_db.owner_email)
    page, _ = await _page_with(owner, ("a.png", PNG))
    asked = asyncio.Event()

    async def silent(self: LocalStorage, *args: Any, **kwargs: Any) -> Any:
        asked.set()
        await asyncio.Event().wait()

    monkeypatch.setattr(LocalStorage, "open" if way == "export" else "put", silent)
    url = f"/api/spaces/{page['space_id']}/{way}"
    if way == "export":
        request = owner.get(url)
    else:
        files = {"Neu.md": b"# Neu\n", "_attachments/Neu/n.txt": b"eine Notiz"}
        request = owner.post(url, content=_zip(files))
    task = asyncio.create_task(request)
    try:
        await asyncio.wait_for(asked.wait(), 10)
        pool: Any = real_db.database.engine.pool
        assert pool.checkedout() == 0
    finally:
        task.cancel()
        await asyncio.gather(task, return_exceptions=True)


@pytest.mark.parametrize("way", ["upload", "import"])
async def test_au3_6_a_file_whose_row_fails_is_left_to_the_cleanup(
    real_db: RealDb,
    make_real_client: MakeRealClient,
    monkeypatch: pytest.MonkeyPatch,
    data_dir: Path,
    way: str,
) -> None:
    owner = await make_real_client()
    await login(owner, real_db.owner_email)
    page, _ = await _page_with(owner)

    async def failing(self: AttachmentService, *args: Any, **kwargs: Any) -> Any:
        raise RuntimeError("late failure")

    monkeypatch.setattr(AttachmentService, "add_stored", failing)
    if way == "upload":
        r = await owner.post(
            f"/api/pages/{page['id']}/attachments", params={"filename": "b.png"}, content=PNG
        )
    else:
        files = {"Neu.md": b"# Neu\n", "_attachments/Neu/b.png": PNG}
        r = await owner.post(f"/api/spaces/{page['space_id']}/import", content=_zip(files))
    assert r.status_code == 500
    assert len(_files(data_dir)) == 1
    loop = DueLoop(real_db.database, clock=SettableClock(utcnow() + 2 * GRACE))
    assert await loop.remove_buried_files() == 1
    assert _files(data_dir) == []
