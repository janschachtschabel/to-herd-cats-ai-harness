"""Audit AU3-3: attachments and the connection pool. It fails at 0126f891."""

import asyncio
from pathlib import Path
from typing import Any

import pytest

from app.core.storage import LocalStorage
from tests.factories import login
from tests.real_db import MakeRealClient, RealDb
from tests.test_wiki_attachment_commit import PNG, _page_with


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
