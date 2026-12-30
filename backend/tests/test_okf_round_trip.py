"""Export, import into another space, export again: the same bundle, and nothing of what
pages say in a log, payload or audit beyond their own entries."""

import json
import logging
from typing import Any

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.outbox import EventOutbox
from app.modules.audit.models import AuditLog
from app.modules.spaces.models import Space
from tests.factories_wiki import Wiki, new_page, publish
from tests.support.okf_check import problems
from tests.test_okf_export import export, upload
from tests.test_private_path_attachment_conversion import _metric_labels
from tests.test_vault_zip import PDF, PNG, bring, other

__all__ = ["other"]


async def write(wiki: Wiki, page: dict[str, Any], text: str) -> None:
    r = await wiki.editor.patch(
        f"/api/pages/{page['id']}", json={"content_md": text, "version": page["version"]}
    )
    assert r.status_code == 200, r.text


async def test_a_bundle_comes_back_the_same(wiki: Wiki, other: Space) -> None:
    editor, space = wiki.editor, wiki.space.id
    top = await publish(editor, await new_page(editor, space, 'Über "uns"'))
    second = await publish(editor, await new_page(editor, space, "Kapitel 10"))
    first = await publish(editor, await new_page(editor, space, "Kapitel 2"))
    deep = await new_page(
        editor, space, "Log", parent_id=top["id"], content_md="> [!note]\n> [[Kapitel 2]]\n"
    )
    picture = await upload(editor, top, "Bild (1).png", PNG)
    paper = await upload(editor, first, "x.pdf", PDF)
    await write(
        wiki,
        top,
        f"# Ä b\n\n![B](/api/attachments/{picture}) [p](/api/attachments/{paper}#page=2)\n\n"
        f"[l](/go/page/{deep['id']}) [[Fehlt]] `[[Kapitel 2]]` $`x_1`$\n",
    )
    await write(wiki, second, f"[so](/go/page/{top['id']}#ae-b)\n")

    once = await export(wiki.admin, wiki.space)
    assert problems(once) == []
    result = await bring(wiki.admin, other, dict(once))
    assert result["skipped"] == []
    again = await export(wiki.admin, other)
    assert problems(again) == []
    assert set(again) == set(once)
    changed = {name for name in once if once[name] != again[name]}
    assert changed <= {"index.md", "log.md"}  # the space's name; a new history
    name = f'"{wiki.space.name}"'.encode()
    assert once["index.md"].replace(name, f'"{other.name}"'.encode()) == again["index.md"]


async def test_what_pages_say_stays_in_them(
    wiki: Wiki, session: AsyncSession, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.DEBUG)
    words = ("Kuendigungsliste", "Abfindungsgeheimnis")
    files: dict[str, bytes | str] = {
        "index.md": f'---\nokf_version: "0.3"\n---\n# {words[1]}\n',
        f"{words[0]}.md": f"---\ntype: X\ndescription: {words[1]}\n---\n{words[1]}",
        f"_attachments/{words[0]}/{words[0]}.pdf": PDF,
        "zu.md": "---\ntype: X\n---\n\x00" + words[1],
    }
    await bring(wiki.admin, wiki.space, files)
    await export(wiki.viewer, wiki.space)
    audits = list(await session.scalars(select(AuditLog)))
    named = [a for a in audits if a.action.split(".")[0] in ("page", "attachment")]
    strict = [json.dumps(a.details) for a in audits if a not in named]
    strict += [json.dumps(e.payload) for e in await session.scalars(select(EventOutbox))]
    strict += [str(r.__dict__) for r in caplog.records]
    strict += _metric_labels()
    assert not [t for t in strict for word in words if word in t]
    assert not [a for a in named if words[1] in json.dumps(a.details)]


async def test_other_odd_texts_come_back(wiki: Wiki, other: Space, session: AsyncSession) -> None:
    text = (
        "| a | b |\n|---|---|\n| [[Ziel\\|x]] | `[[Ziel]]` |\n\n- a\n  - [[Ziel#Ä & b]]\n"
        "    ```\n    [[Ziel]]\n    ```\n\n![[Ziel]]\n\n> [!note]\n> <b>x</b>\n\n---\nEnde  \n"
    )
    await publish(wiki.editor, await new_page(wiki.editor, wiki.space.id, "Ziel"))
    await publish(wiki.editor, await new_page(wiki.editor, wiki.space.id, "Q", content_md=text))
    once = await export(wiki.admin, wiki.space)
    await bring(wiki.admin, other, dict(once))
    again = await export(wiki.admin, other)
    assert once["q.md"] == again["q.md"]
