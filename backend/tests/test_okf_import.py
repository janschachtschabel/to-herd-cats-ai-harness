"""A bundle in the Open Knowledge Format into a space (`wiki/okf/importing.py`)."""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.wiki.models import Attachment, PageStatus
from tests.factories_wiki import Wiki
from tests.support.okf_check import problems
from tests.test_okf_export import export
from tests.test_vault_zip import PDF, PNG, bring, other, pages

__all__ = ["other"]

ROOT = """---
okf_version: "0.3"
title: Sales
---

# Tables

* [Tables](tables/) - All of them
* [Metrics](/metrics.md)
"""
BUNDLE: dict[str, bytes | str] = {
    "sales/index.md": ROOT,
    "sales/log.md": "# Directory Update Log\n\n## 2026-01-01\n\n* **Creation**: x\n",
    "sales/metrics.md": (
        "---\n"
        "type: Metric\n"
        "title: Weekly Orders\n"
        "description: Orders a week.\n"
        "tags: [kpi, sales]\n"
        "generated: {by: agent/2.1, at: 2026-05-01T10:00:00Z}\n"
        "x-acme-owner: finance # stays\n"
        "---\n"
        "From [orders](/tables/orders.md#Schema) and [gone](./gone.md).\n"
    ),
    "sales/tables/index.md": (
        "# All tables\n\n* [Orders](orders.md)\n* [Customers](customers.md) - Who buys\n"
    ),
    "sales/tables/customers.md": "---\ntype: Table\nstatus: draft\n---\n# Customers\n",
    "sales/tables/orders.md": (
        "---\ntype: Table\n---\n# Orders\n\n![ERD](../img/erd%201.png)\n\nSee [all](./).\n"
    ),
    "sales/img/erd 1.png": PNG,
    "sales/docs/terms.pdf": PDF,
}


async def files_of(session: AsyncSession, wiki: Wiki) -> dict[str, Attachment]:
    rows = await session.scalars(select(Attachment).where(Attachment.space_id == wiki.space.id))
    return {file.filename: file for file in rows}


async def test_a_foreign_bundle_becomes_pages(wiki: Wiki, session: AsyncSession) -> None:
    result = await bring(wiki.admin, wiki.space, BUNDLE)
    assert result["skipped"] == [
        {"path": "sales/index.md", "reason": "reserved"},
        {"path": "sales/log.md", "reason": "reserved"},
    ]
    assert (result["created"], result["attachments"], result["locked"]) == (4, 2, 0)
    made = await pages(session, wiki.space)
    assert set(made) == {"Tables", "Weekly Orders", "Orders", "Customers", "Ablage"}
    tables, orders, metrics = made["Tables"], made["Orders"], made["Weekly Orders"]
    assert [tables.sort_order < metrics.sort_order, tables.path] == [True, "tables"]
    assert orders.path == "tables/orders"
    assert orders.sort_order < made["Customers"].sort_order
    assert made["Customers"].status == PageStatus.DRAFT
    assert orders.status == PageStatus.PUBLISHED
    assert metrics.properties == (
        "type: Metric\ndescription: Orders a week.\n"
        "generated: {by: agent/2.1, at: 2026-05-01T10:00:00Z}\nx-acme-owner: finance # stays"
    )
    assert metrics.content_md == (
        f"From [orders](/go/page/{orders.id}#schema) and [gone](./gone.md).\n"
    )
    assert tables.content_md == (
        f"# All tables\n\n* [Orders](/go/page/{orders.id})\n"
        f"* [Customers](/go/page/{made['Customers'].id}) - Who buys\n"
    )
    files = await files_of(session, wiki)
    assert files["erd 1.png"].page_id == orders.id
    assert files["terms.pdf"].page_id == made["Ablage"].id
    assert f"![ERD](/api/attachments/{files['erd 1.png'].id})" in orders.content_md
    assert f"See [all](/go/page/{tables.id})." in orders.content_md

    bundle = await export(wiki.viewer, wiki.space)
    assert problems(bundle) == []
    out = bundle["metrics.md"].decode()
    assert (
        "generated: {by: agent/2.1, at: 2026-05-01T10:00:00Z}\nx-acme-owner: finance # stays" in out
    )
    assert '\ntags:\n  - "kpi"\n  - "sales"\n' in out
    assert "type: Metric\n" in out and "[orders](tables/orders.md#schema)" in out


async def test_what_is_there_stays(wiki: Wiki, session: AsyncSession) -> None:
    await bring(wiki.admin, wiki.space, BUNDLE)
    before = {title: page.version for title, page in (await pages(session, wiki.space)).items()}
    more = {**BUNDLE, "sales/new.md": "---\ntype: X\n---\nTo [orders](tables/orders.md).\n"}
    result = await bring(wiki.admin, wiki.space, more)
    assert result["created"] == 1
    assert [s["reason"] for s in result["skipped"]].count("exists") == 3
    made = await pages(session, wiki.space)
    assert made["New"].content_md == f"To [orders](/go/page/{made['Orders'].id}).\n"
    assert {t: p.version for t, p in made.items() if t != "New"} == before


async def test_a_locked_bundle_arrives_locked(
    wiki: Wiki, other: object, session: AsyncSession
) -> None:
    root = (
        '---\nokf_version: "0.3"\nx-to-herd-cats-ai-version: "1.4.0"\n'
        'x-to-herd-cats-ai-locked-files: "_attachments/to-herd-cats-ai.json"\n---\n'
    )
    lock = "---\ntype: Wiki Page\nx-to-herd-cats-ai-locked: true\n---\n"
    result = await bring(
        wiki.admin,
        wiki.space,
        {
            "index.md": root,
            "a.md": "---\ntype: Wiki Page\n---\nA",
            "b.md": lock + "B ![x](_attachments/b/b.png)",
            "kaputt.md": lock + "\x00",
            "_attachments/a/zu.png": PNG,
            "_attachments/a/offen.png": PNG,
            "_attachments/b/b.png": PNG,
        },
    )
    assert result["skipped"] == [{"path": "kaputt.md", "reason": "invalid_text"}]
    made = await pages(session, wiki.space)
    assert (made["A"].no_ai, made["B"].no_ai) == (False, True)
    files = await files_of(session, wiki)
    assert files["zu.png"].no_ai and files["b.png"].no_ai
    assert files["offen.png"].no_ai  # in doubt: a locked page was left out


async def test_the_files_of_a_draft_left_out_stay_out(wiki: Wiki, session: AsyncSession) -> None:
    result = await bring(
        wiki.admin,
        wiki.space,
        {
            "index.md": '---\nokf_version: "0.3"\n---\n',
            "a.md": "---\ntype: X\nstatus: draft\n---\n" + "x" * 200_001,
            "_attachments/a/a.png": PNG,
        },
    )
    assert [s["reason"] for s in result["skipped"]] == ["reserved", "too_large", "too_large"]
    assert await files_of(session, wiki) == {}


async def test_hostile_front_matter_never_breaks_an_import(
    wiki: Wiki, session: AsyncSession
) -> None:
    result = await bring(
        wiki.admin,
        wiki.space,
        {
            "index.md": '---\nokf_version: "0.3"\n---\n',
            "nul.md": '---\ntype: X\ntitle: "a\\0b"\n---\n',
            "half.md": '---\ntype: X\ntitle: "a\\ud800b"\n---\n',
            "broken.md": "---\ntype: [\n---\nText",
            "../out.md": "x",
            "Gleich.md": "---\ntype: X\n---\neins",
            "gleich.md": "---\ntype: X\n---\nzwei",
        },
    )
    assert {s["path"]: s["reason"] for s in result["skipped"]} == {
        "index.md": "reserved",
        "nul.md": "invalid_text",
        "half.md": "invalid_text",
        "../out.md": "unsafe_path",
    }
    assert result["created"] == 3
    made = await pages(session, wiki.space)
    assert made["Broken"].properties == "type: ["


async def test_only_who_runs_the_space_imports(wiki: Wiki) -> None:
    r = await wiki.editor.post(f"/api/spaces/{wiki.space.id}/import", content=b"")
    assert r.status_code == 403
