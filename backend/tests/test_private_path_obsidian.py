"""The private path of a connected vault (spec 2026-12-25-obsidian): what a note says,
its key and the name of the connection show in no log line, outbox payload, metric label
or audit entry; a path only where every page's own `page.*` and `attachment.*` entry
names it."""

import json
import logging

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.outbox import EventOutbox
from app.modules.audit.models import AuditLog
from tests.factories_obsidian import Connected, connected
from tests.test_private_path_attachment_conversion import _metric_labels

__all__ = ["connected"]

WORDS = ("Kuendigungsliste", "Abfindungsgeheimnis", "Wolkenkuckucksheim")


async def test_what_a_vault_holds_reaches_the_wiki_and_nothing_else(
    connected: Connected, session: AsyncSession, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.DEBUG)
    plugin = connected.plugin
    path, text = f"{WORDS[0]}/Plan {WORDS[0]}.md", f"{WORDS[1]} #{WORDS[2]}"
    made = await plugin.note(path, text)
    await plugin.entries()
    await plugin.call("GET", f"/notes/{made['id']}")
    stale = {"path": path, "text": text, "id": made["id"], "version": 99}
    assert (await plugin.call("PUT", "/notes", json=stale)).status_code == 409
    file = await plugin.file(f"{WORDS[0]}.txt", text.encode())
    assert (await plugin.call("GET", f"/files/{file['id']}")).status_code == 200
    params = {"version": made["version"]}
    assert (await plugin.call("DELETE", f"/notes/{made['id']}", params=params)).status_code == 204

    audits = list(await session.scalars(select(AuditLog)))
    named = [a for a in audits if a.action.split(".")[0] in ("page", "attachment", "tag")]
    assert any(WORDS[0] in json.dumps(a.details) for a in named)  # the search would see it
    strict = [json.dumps(a.details) for a in audits if a not in named]
    strict += [json.dumps(e.payload) for e in await session.scalars(select(EventOutbox))]
    strict += [str(r.__dict__) for r in caplog.records]
    strict += _metric_labels()
    hidden = (*WORDS, plugin.key, plugin.key.removeprefix("herd_obs_"), "Laptop")
    assert not [t for t in strict for word in hidden if word in t]
    assert not [a for a in named if WORDS[1] in json.dumps(a.details)]
