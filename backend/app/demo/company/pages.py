"""The company's wiki pages, through the public API: below the handbook what a team
writes down for itself, a project's pages, and the customer service's. The texts are
Markdown files (`pages/<language>/<key>.md`, the title its first line)."""

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import httpx

from app.demo.api import Locale, call
from app.demo.company.words import Words
from app.demo.pages import upload

TEXTS = Path(__file__).parent / "pages"


@dataclass(frozen=True)
class PageSpec:
    key: str
    author: str
    parent: str | None = None  # another page's key; `handbook` is the demo's own
    tags: tuple[str, ...] = ()
    draft: bool = False
    no_ai: bool = False


NORTH = (
    PageSpec("week", "anna", "handbook", ("team",)),
    PageSpec("remote", "anna", "handbook", ("team", "rule")),
    PageSpec("meetings", "anna", "handbook", ("rule",)),
    PageSpec("travel", "anna", "handbook", ("rule",)),
    PageSpec("security", "eva", "handbook", ("rule",)),
    PageSpec("staffing", "anna", "handbook", no_ai=True),
    PageSpec("project", "ben", tags=("crane",)),
    PageSpec("charter", "ben", "project", ("crane",)),
    PageSpec("decisions", "ben", "project", ("crane",)),
    PageSpec("risks", "ben", "project", ("crane",)),
    PageSpec("minutes", "farid", "project", ("crane",)),
    PageSpec("lessons", "ben", "project", draft=True),
)
SERVICE = (
    PageSpec("service", "david"),
    PageSpec("faq", "eva", "service"),
    PageSpec("snippets", "david", "service"),
    PageSpec("report", "david", "service", ("fault",)),
    PageSpec("escalation", "david", "service", ("fault",)),
)

BUDGET: dict[Locale, tuple[str, str]] = {
    "de": (
        "budget-kranich.csv",
        "Posten,Betrag in Euro,Anteil\n"
        "Lizenzen,14400,30 %\n"
        "Einrichtung und Übernahme,16800,35 %\n"
        "Schulung vor Ort,6200,13 %\n"
        "Reisen,2200,5 %\n"
        "Leihgeräte,1200,2 %\n"
        "Reserve,7200,15 %\n"
        "Summe,48000,100 %\n",
    ),
    "en": (
        "budget-crane.csv",
        "Item,Amount in euros,Share\n"
        "Licences,14400,30%\n"
        "Setup and import,16800,35%\n"
        "Training on site,6200,13%\n"
        "Travel,2200,5%\n"
        "Loan devices,1200,2%\n"
        "Reserve,7200,15%\n"
        "Total,48000,100%\n",
    ),
}


def text_of(locale: Locale, key: str) -> tuple[str, str]:
    """A page's title and body as written, its marks not yet filled in."""
    title, _, body = (TEXTS / locale / f"{key}.md").read_text(encoding="utf-8").partition("\n")
    return title.removeprefix("# "), body


async def build(
    people: dict[str, httpx.AsyncClient],
    space_id: str,
    specs: tuple[PageSpec, ...],
    words: Words,
    *,
    tags: dict[str, str],
    made: dict[str, str],
) -> None:
    """Writes the pages in order; `made`: page ids by key, added to."""
    for spec in specs:
        client = people[spec.author]
        title, body = text_of(words.locale, spec.key)
        page = await call(
            client,
            "POST",
            f"/api/spaces/{space_id}/pages",
            {
                "title": title,
                "content_md": words.fill(body)[0],
                "parent_id": made[spec.parent] if spec.parent else None,
            },
        )
        made[spec.key] = str(page["id"])
        path = f"/api/pages/{page['id']}"
        if spec.no_ai:  # before it is published: no agent ever sees it
            page = await _put(client, f"{path}/ai-lock", page, no_ai=True)
        if spec.tags:
            page = await _put(client, f"{path}/tags", page, tag_ids=[tags[t] for t in spec.tags])
        if not spec.draft:
            await call(client, "POST", f"{path}/publish", {"version": page["version"]})


async def _put(
    client: httpx.AsyncClient, path: str, page: dict[str, Any], **body: object
) -> dict[str, Any]:
    changed: dict[str, Any] = await call(client, "PUT", path, body | {"version": page["version"]})
    return changed


async def extend_handbook(anna: httpx.AsyncClient, handbook_id: str, words: Words) -> None:
    """The links to the new pages, below what the handbook says already (a proposal an
    agent made for it before still merges)."""
    path = f"/api/pages/{handbook_id}"
    page = await call(anna, "GET", path)
    content = page["content_md"].rstrip("\n") + "\n" + text_of(words.locale, "handbook")[1]
    await call(anna, "PATCH", path, {"content_md": content, "version": page["version"]})


async def attach_budget(ben: httpx.AsyncClient, page_id: str, locale: Locale) -> str:
    return await upload(ben, page_id, *BUDGET[locale])
