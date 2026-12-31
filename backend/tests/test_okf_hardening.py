"""What the review of the OKF exchange found: locks, hostile archives, losses."""

import time
import unicodedata
import uuid
from typing import Any

import pytest
import yaml
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.spaces.models import Space
from app.modules.wiki.models import Attachment
from app.modules.wiki.okf import index
from app.modules.wiki.okf.concept import read_concept, write_concept
from app.modules.wiki.okf.paths import FileRow, PageRow, Paths
from tests.factories_wiki import Wiki, new_page, publish
from tests.test_okf_export import export, upload
from tests.test_okf_round_trip import write
from tests.test_vault_zip import PNG, bring, other, pack, pages, unpack

__all__ = ["other"]
ROOT = '---\nokf_version: "0.3"\n---\n'


async def files_of(session: AsyncSession, space: Space) -> dict[str, Attachment]:
    rows = await session.scalars(select(Attachment).where(Attachment.space_id == space.id))
    return {f.filename: f for f in rows}


async def set_props(wiki: Wiki, page: dict[str, Any], text: str) -> dict[str, Any]:
    r = await wiki.editor.put(
        f"/api/pages/{page['id']}/properties", json={"properties": text, "version": page["version"]}
    )
    assert r.status_code == 200, r.text
    return dict(r.json())


# --- locks


async def test_markdown_export_of_typed_pages_keeps_its_lock(
    wiki: Wiki, other: Space, session: AsyncSession
) -> None:
    """The app's own Markdown export, every page with a `type`, no attachment."""
    page = await publish(wiki.editor, await new_page(wiki.editor, wiki.space.id, "Geheim"))
    page = await set_props(wiki, page, "type: Table")
    wiki.space.ai_policy = "none"  # type: ignore[assignment]
    await session.flush()
    r = await wiki.admin.get(f"/api/spaces/{wiki.space.id}/export")
    archive = unpack(r.content)
    assert b"no_ai: true" in archive["geheim.md"]
    await bring(wiki.admin, other, dict(archive))
    assert (await pages(session, other))["Geheim"].no_ai


async def test_many_locked_files_stay_locked(wiki: Wiki, session: AsyncSession) -> None:
    """Beyond what one front matter may hold."""
    names = [f"_attachments/a/{'x' * 80}-{i}.png" for i in range(249)] + ["_attachments/a/zu.png"]
    root = index.root_listing("S", "1.4.0", [index.Listed("A", "a")], locked=True)
    result = await bring(
        wiki.admin,
        wiki.space,
        {
            "index.md": root,
            index.MANIFEST: index.manifest(dict.fromkeys(names, True)),
            "a.md": write_concept("A", "![x](_attachments/a/zu.png)"),
            "b.md": write_concept("B", "[[Fehlt]]", locked=True),
            "_attachments/a/zu.png": PNG,
        },
    )
    made, files = await pages(session, wiki.space), await files_of(session, wiki.space)
    by_path = {page.path: page for page in made.values()}
    state = {"page b": by_path["b"].no_ai, "file": files["zu.png"].no_ai if files else None}
    assert state == {"page b": True, "file": True}, result


@pytest.mark.parametrize(
    "manifest", [None, "{", '{"files": {"_attachments/a/andere.png": false}}', '{"files": 7}']
)
async def test_files_are_locked_in_doubt(
    wiki: Wiki, session: AsyncSession, manifest: str | None
) -> None:
    files: dict[str, bytes | str] = {
        "index.md": index.root_listing("S", "1.4.0", [], locked=True) + "[" * 300_000,
        "a.md": write_concept("A", "x"),
        "_attachments/a/zu.png": PNG,
    }
    if manifest is not None:
        files[index.MANIFEST] = manifest
    await bring(wiki.admin, wiki.space, files)
    assert (await files_of(session, wiki.space))["zu.png"].no_ai


async def test_a_locked_file_in_another_unicode_form_stays_locked(
    wiki: Wiki, session: AsyncSession
) -> None:
    name = "_attachments/a/Zürich.png"
    root = index.root_listing("S", "1.4.0", [index.Listed("A", "a")], locked=True)
    await bring(
        wiki.admin,
        wiki.space,
        {
            "index.md": root,
            index.MANIFEST: index.manifest({name: True}),
            "a.md": write_concept("A", "![x](_attachments/a/Z%C3%BCrich.png)"),
            unicodedata.normalize("NFD", name): PNG,
        },
    )
    file = (await files_of(session, wiki.space))["Zürich.png"]
    made = await pages(session, wiki.space)
    assert (file.no_ai, str(file.id) in made["A"].content_md) == (True, True)


async def test_the_files_of_a_locked_concept_too_deep_are_locked(
    wiki: Wiki, session: AsyncSession
) -> None:
    deep = "/".join("abcdefghijklmnopq")
    result = await bring(
        wiki.admin,
        wiki.space,
        {
            "index.md": ROOT,
            f"{deep}.md": write_concept("Tief", "x", locked=True, draft=True),
            f"_attachments/{deep}/zu.png": PNG,
        },
    )
    files = await files_of(session, wiki.space)
    assert not files or files["zu.png"].no_ai, result


# --- hostile


async def test_a_name_of_many_digits_is_no_500(wiki: Wiki) -> None:
    files: dict[str, bytes | str] = {"index.md": ROOT, "9" * 5000 + ".md": "---\ntype: X\n---\n"}
    r = await wiki.admin.post(f"/api/spaces/{wiki.space.id}/import", content=pack(files))
    assert r.status_code == 200


async def test_front_matter_costs_little(wiki: Wiki, monkeypatch: pytest.MonkeyPatch) -> None:
    """Counted, never timed: each front matter goes through the YAML reader once (and once
    through its check of the nesting), and through libyaml, which is ten times as fast."""
    front = "type: X\n" + "".join(f"k{i}: [a, b, {{c: d}}]\n" for i in range(900))
    files: dict[str, bytes | str] = {f"p{i}.md": f"---\n{front}---\n" for i in range(40)}
    read = {"load": 0, "parse": 0}

    def counting(name: str) -> None:
        real = getattr(yaml, name)

        def count(text: str, Loader: Any = None) -> Any:  # noqa: N803 -- yaml's own name
            read[name] += len(text)
            assert issubclass(Loader, yaml.CSafeLoader)
            return real(text, Loader)

        monkeypatch.setattr(yaml, name, count)

    counting("load")
    counting("parse")
    r = await wiki.admin.post(f"/api/spaces/{wiki.space.id}/import", content=pack(files))
    assert r.status_code == 200
    whole = len(front) * len(files)
    assert 0.99 * whole < read["load"] < 1.01 * whole
    assert 0.99 * whole < read["parse"] < 1.01 * whole


# --- data loss


async def test_page_links_in_other_forms_leave_as_paths(wiki: Wiki, other: Space) -> None:
    a = await publish(wiki.editor, await new_page(wiki.editor, wiki.space.id, "A"))
    b = await publish(wiki.editor, await new_page(wiki.editor, wiki.space.id, "B"))
    pic = await upload(wiki.editor, a, "p.png", PNG)
    await write(
        wiki,
        a,
        f"[x][ref]\n\n[ref]: /go/page/{b['id']}\n\n"
        f"[![P](/api/attachments/{pic})](/go/page/{b['id']})\n",
    )
    out = (await export(wiki.admin, wiki.space))["a.md"].decode()
    assert "/go/page/" not in out, out


async def test_a_linked_picture_of_a_foreign_bundle_links(
    wiki: Wiki, session: AsyncSession
) -> None:
    await bring(
        wiki.admin,
        wiki.space,
        {
            "index.md": ROOT,
            "a.md": "---\ntype: X\n---\n[![P](p.png)](b.md) [r]\n\n[r]: b.md\n",
            "b.md": "---\ntype: X\n---\n",
            "p.png": PNG,
        },
    )
    made = await pages(session, wiki.space)
    assert made["A"].content_md.count(f"/go/page/{made['B'].id}") == 2, made["A"].content_md


async def test_a_reference_link_goes_out_as_it_came(wiki: Wiki) -> None:
    text = "[r]\n\n[r]: b.md\n"
    await bring(
        wiki.admin,
        wiki.space,
        {
            "index.md": ROOT,
            "a.md": f"---\ntype: X\n---\n{text}",
            "b.md": "---\ntype: X\n---\n",
        },
    )
    assert (await export(wiki.admin, wiki.space))["a.md"].decode().endswith(text)


async def test_a_page_with_many_properties_comes_back(
    wiki: Wiki, other: Space, session: AsyncSession
) -> None:
    page = await publish(wiki.editor, await new_page(wiki.editor, wiki.space.id, "Voll"))
    await set_props(wiki, page, "note: " + "x" * 19_950)
    result = await bring(wiki.admin, other, dict(await export(wiki.admin, wiki.space)))
    assert result["skipped"] == []


def test_a_title_that_reads_as_a_date_is_kept() -> None:
    assert read_concept("---\ntype: X\ntitle: 2026-12-30\n---\n# Kopf\n", "a").title == "2026-12-30"


def test_a_title_that_reads_as_a_boolean_is_kept() -> None:
    assert read_concept("---\ntype: X\ntitle: No\n---\n", "a").title == "No"


def test_tags_of_another_shape_and_a_status_come_out_again() -> None:
    front = "type: X\ntags: [{name: a}]\nstatus: stable"
    read = read_concept(f"---\n{front}\n---\n", "a")
    out = write_concept(read.title, read.body, properties=read.properties, tags=read.tags)
    assert ("tags: [{name: a}]" in out, "status: stable" in out) == (True, True), out


async def test_what_another_tool_added_to_our_bundle_is_no_loss(
    wiki: Wiki, session: AsyncSession
) -> None:
    root = index.root_listing("S", "1.4.0", [], locked=False)
    own = "# Neu\n\nEin langer Text, den ein anderes Werkzeug schrieb.\n"
    typed = "---\ntype: X\n---\n"
    result = await bring(
        wiki.admin,
        wiki.space,
        {
            "index.md": root,
            "neu/index.md": own,
            "neu/log.md": "# Log\n\nEin Verlauf.\n",
            "neu/a.md": typed,
            "alt.md": typed,
            "alt/index.md": own,
            "alt/b.md": typed,
        },
    )
    assert {s["path"] for s in result["skipped"]} == {"neu/log.md", "alt/index.md"}
    assert (await pages(session, wiki.space))["Neu"].content_md == own


def test_many_files_of_one_name_cost_little() -> None:
    page = PageRow(uuid.uuid4(), None, "a", "A", 0)
    files = [FileRow(uuid.uuid4(), page.id, "x.png") for _ in range(20_000)]
    files.insert(1, FileRow(uuid.uuid4(), page.id, "X (3).png"))
    began = time.process_time()
    paths = list(Paths.of([page], files).file.values())
    assert time.process_time() - began < 5
    assert len({path.lower() for path in paths}) == len(files)
    assert paths[:4] == [f"_attachments/a/{n}.png" for n in ("x", "X (3)", "x (2)", "x (4)")]


def test_a_property_that_stands_in_no_line_of_its_own() -> None:
    for properties in ("{type: X, a: 1}", "? a\n: b"):
        text = write_concept("T", "B", properties=properties)
        assert read_concept(text, "t").title == "T"
        assert read_concept(text, "t").properties == properties
