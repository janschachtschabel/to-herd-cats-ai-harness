"""What the second review of the OKF exchange found: damaged and hostile bundles, losses."""

import io
import subprocess
import sys
import tracemalloc
import zipfile

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.spaces.models import Space
from app.modules.wiki.models import PageStatus
from app.modules.wiki.okf import index
from app.modules.wiki.okf.bundle import Bundle, fill
from app.modules.wiki.okf.concept import read_concept, write_concept
from app.modules.wiki.okf.reading import read_all
from tests.factories_wiki import Wiki, new_page, publish
from tests.test_okf_export import export, upload
from tests.test_okf_hardening import ROOT, files_of
from tests.test_okf_round_trip import write
from tests.test_vault_zip import PNG, bring, other, pack, pages

__all__ = ["other"]
TYPED = "---\ntype: X\n---\n"


# --- 2: hostile


def test_brackets_in_a_title_never_end_the_process() -> None:
    """Closing brackets in a string let the depth count start far below zero."""
    code = (
        "import threading\n"
        "from app.modules.wiki.okf.concept import read_concept\n"
        "n = 50_000\n"
        "front = 'type: X\\ntitle: [\"' + ']' * n + '\", ' + '[' * n\n"
        "t = threading.Thread(target=read_concept, args=(f'---\\n{front}\\n---\\n', 'a'))\n"
        "t.start(); t.join()\n"
    )
    done = subprocess.run([sys.executable, "-c", code], capture_output=True, timeout=60)
    assert done.returncode == 0, f"killed by signal {-done.returncode}"


def test_refused_concepts_are_not_all_held_in_memory() -> None:
    """A small archive whose front matters are far too long: reading keeps each of them."""
    count = 40
    files: dict[str, bytes | str] = {"index.md": ROOT}
    front = "type: X\nnote: 😀" + "x" * 840_000
    files |= {f"p{i}.md": f"---\n{front}\n---\n" for i in range(count)}
    data = pack(files)
    with zipfile.ZipFile(io.BytesIO(data)) as zipped:
        bundle = Bundle()
        fill(bundle, zipped, lambda info, reason: None)
        tracemalloc.start()
        read = read_all(zipped, bundle, {})
        held = tracemalloc.get_traced_memory()[0]
        tracemalloc.stop()
    assert {r.refused for r in read.values()} == {"too_large"}
    assert held < 20 * 1024 * 1024, f"{held >> 20} MiB held for {count} files, {len(data)} bytes"


# --- 1: locks and drafts


async def test_a_listing_that_says_no_ai_makes_no_open_page(
    wiki: Wiki, session: AsyncSession
) -> None:
    await bring(
        wiki.admin,
        wiki.space,
        {
            "index.md": ROOT,
            "geheim/index.md": "---\nno_ai: true\nstatus: draft\n---\nGeheimer Text.\n",
            "geheim/a.md": TYPED,
        },
    )
    page = (await pages(session, wiki.space))["Geheim"]
    assert "Geheimer Text." not in page.content_md or (page.no_ai, page.status) == (
        True,
        PageStatus.DRAFT,
    )


@pytest.mark.parametrize("draft", [False, True])
async def test_a_part_of_our_bundle_keeps_its_locks(
    wiki: Wiki, other: Space, session: AsyncSession, draft: bool
) -> None:
    """Repacked without the root's `index.md`: a link to a page that does not exist yet
    makes it a vault, whose reader does not know our lock."""
    page = await new_page(wiki.editor, wiki.space.id, "Geheim", content_md="[[Fehlt]]\n")
    if not draft:
        await publish(wiki.editor, page)
    wiki.space.ai_policy = "none"  # type: ignore[assignment]
    await session.flush()
    out = await export(wiki.admin, wiki.space)
    assert b"x-to-herd-cats-ai-locked: true" in out["geheim.md"]
    await bring(wiki.admin, other, {"geheim.md": out["geheim.md"]})
    assert (await pages(session, other))["Geheim"].no_ai


async def test_front_matter_without_a_key_at_a_line_start_locks(
    wiki: Wiki, session: AsyncSession
) -> None:
    await bring(
        wiki.admin,
        wiki.space,
        {
            "index.md": ROOT,
            "a.md": "---\n{type: X, no_ai: true, status: draft}\n---\nA\n",
            "b.md": "---\n  type: X\n  no_ai: true\n  status: draft\n---\nB\n",
        },
    )
    made = await pages(session, wiki.space)
    state = {t: (made[t].no_ai, made[t].status == PageStatus.DRAFT) for t in ("A", "B")}
    assert state == {"A": (True, True), "B": (True, True)}


async def test_a_file_a_locked_page_shows_is_locked_when_its_links_do_not_fit(
    wiki: Wiki, session: AsyncSession
) -> None:
    result = await bring(
        wiki.admin,
        wiki.space,
        {
            "index.md": ROOT,
            "a.md": "---\ntype: X\nno_ai: true\n---\n![P](img/zu.png)\n" + "[b](b.md) " * 5_000,
            "b.md": TYPED,
            "img/zu.png": PNG,
        },
    )
    assert (await pages(session, wiki.space))["A"].no_ai
    assert (await files_of(session, wiki.space))["zu.png"].no_ai, result


def test_a_quoted_status_of_an_unreadable_front_matter_is_a_draft() -> None:
    read = read_concept('---\ntype: X\n"status": draft\n"no_ai": true\nbad: [\n---\n', "a")
    assert (read.no_ai, read.draft) == (True, True)


async def test_a_locked_duplicate_locks(wiki: Wiki, session: AsyncSession) -> None:
    """An archive updated by appending holds a page twice; the later one is the current."""
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as zipped, pytest.warns(UserWarning):
        zipped.writestr("index.md", ROOT)
        zipped.writestr("a.md", write_concept("A", "x"))
        zipped.writestr("a.md", write_concept("A", "x", locked=True))
    r = await wiki.admin.post(f"/api/spaces/{wiki.space.id}/import", content=buffer.getvalue())
    assert r.status_code == 200
    assert (await pages(session, wiki.space))["A"].no_ai


# --- 3: losses


@pytest.mark.parametrize(
    "link", ["[a [b] c]({})", "[zwei\nZeilen]({})", "[`a[0]`]({})", "[x]({} 'Titel')"]
)
@pytest.mark.parametrize("to", ["page", "file"])
async def test_a_link_the_export_rewrites_comes_back(
    wiki: Wiki, other: Space, session: AsyncSession, link: str, to: str
) -> None:
    a = await publish(wiki.editor, await new_page(wiki.editor, wiki.space.id, "A"))
    b = await publish(wiki.editor, await new_page(wiki.editor, wiki.space.id, "B"))
    file = await upload(wiki.editor, a, "p.png", PNG)
    target = f"/go/page/{b['id']}" if to == "page" else f"/api/attachments/{file}"
    await write(wiki, a, link.format(target) + "\n")
    await bring(wiki.admin, other, dict(await export(wiki.admin, wiki.space)))
    made = await pages(session, other)
    new = made["B"].id if to == "page" else (await files_of(session, other))["p.png"].id
    assert str(new) in made["A"].content_md, made["A"].content_md


async def test_a_long_page_with_links_comes_back(
    wiki: Wiki, other: Space, session: AsyncSession
) -> None:
    await publish(wiki.editor, await new_page(wiki.editor, wiki.space.id, "Ziel"))
    text = "[[Ziel]] und Text\n" * 10_000
    await publish(wiki.editor, await new_page(wiki.editor, wiki.space.id, "Lang", content_md=text))
    result = await bring(wiki.admin, other, dict(await export(wiki.admin, wiki.space)))
    assert "Lang" in await pages(session, other), result["skipped"]


async def test_links_that_do_not_fit_are_said(wiki: Wiki, session: AsyncSession) -> None:
    result = await bring(
        wiki.admin,
        wiki.space,
        {"index.md": ROOT, "a.md": TYPED + "[b](b.md) " * 5_000, "b.md": TYPED},
    )
    made = await pages(session, wiki.space)
    told = any(s["path"] == "a.md" for s in result["skipped"])
    assert "/go/page/" in made["A"].content_md or told


def test_a_comment_among_the_tags_loses_nothing() -> None:
    front = "type: Table\ntitle: Orders\ntags:\n# wichtig\n- a\n- b"
    read = read_concept(f"---\n{front}\n---\n", "o-1")
    assert (read.title, read.typed, read.tags) == ("Orders", True, ["a", "b"])


def test_nothing_is_no_word() -> None:
    read = read_concept("---\ntype: X\ntitle: ~ # offen\ntags: [a, null, ~]\n---\n# Kopf\n", "a")
    assert (read.title, read.tags) == ("Kopf", ["a"])


def test_a_type_that_reads_as_a_number_goes_out_as_text() -> None:
    read = read_concept("---\ntype: 2024\nowner: finance\n---\n", "a")
    out = write_concept(read.title, read.body, properties=read.properties)
    assert 'type: "2024"\n' in out and "\nowner: finance\n" in out, out


def test_tags_of_another_shape_stay_beside_the_pages_own() -> None:
    out = write_concept("T", "", properties="tags: [{name: a}]", tags=["neu"])
    assert "name: a" in out, out


# --- 4: the document


@pytest.mark.parametrize("own", ["no_ai: true", "status: published"])
async def test_a_bundle_without_a_version_counts(
    wiki: Wiki, session: AsyncSession, own: str
) -> None:
    """Every file names a `type`, none links with `[[…]]`."""
    await bring(
        wiki.admin,
        wiki.space,
        {"a.md": f"---\ntype: X\n{own}\n---\n[b](b.md)\n", "b.md": TYPED},
    )
    made = await pages(session, wiki.space)
    assert f"/go/page/{made['B'].id}" in made["A"].content_md


async def test_a_listing_that_cannot_be_read_is_said(wiki: Wiki) -> None:
    result = await bring(
        wiki.admin,
        wiki.space,
        {"index.md": ROOT, "x/index.md": "# Wichtig\n\x00", "x/a.md": TYPED},
    )
    assert "x/index.md" in {s["path"] for s in result["skipped"]}


async def test_what_another_tool_listed_in_our_bundle_is_no_loss(
    wiki: Wiki, session: AsyncSession
) -> None:
    line = "* [Handbuch](https://example.com/h) - Alles Weitere"
    result = await bring(
        wiki.admin,
        wiki.space,
        {
            "index.md": index.root_listing("S", "1.4.0", [], locked=False),
            "neu/index.md": f"# Pages\n\n{line}\n",
            "neu/a.md": TYPED,
        },
    )
    page = (await pages(session, wiki.space))["Neu"]
    assert line in page.content_md or result["skipped"], result


async def test_a_long_manifest_is_read(wiki: Wiki, session: AsyncSession) -> None:
    """1,900 files with long names, one of them locked: an export of the app's."""
    files = {f"_attachments/a/{'名' * 160}-{i}.png": i == 0 for i in range(1_900)}
    files["_attachments/a/offen.png"] = False
    await bring(
        wiki.admin,
        wiki.space,
        {
            "index.md": index.root_listing("S", "1.4.0", [], locked=True),
            index.MANIFEST: index.manifest(files),
            "a.md": write_concept("A", "x"),
            "_attachments/a/offen.png": PNG,
        },
    )
    assert not (await files_of(session, wiki.space))["offen.png"].no_ai
