"""The demo's two wiki pages (M2), through the public API: "Handbuch" ("Handbook") and
below it "Urlaub" ("Leave"), both published; the second is changed and restored, so
its discussion gets three system entries (created, published, version restored)."""

from dataclasses import dataclass

import httpx

from app.demo.api import Locale, call


@dataclass(frozen=True)
class PageTexts:
    handbook_title: str
    handbook: str
    leave_title: str
    leave: str
    draft: str  # the line added and taken back by the restore


TEXTS: dict[Locale, PageTexts] = {
    "de": PageTexts(
        handbook_title="Handbuch",
        handbook=(
            "Wie wir im Team Nord arbeiten. Fragen gern in **#team-nord** oder in der "
            "Diskussion\neiner Seite.\n\n- [[Urlaub]]\n"
        ),
        leave_title="Urlaub",
        leave="""- 30 Tage im Jahr, Teilzeit anteilig.
- Anträge zwei Wochen vorher im Team abstimmen.
""",
        draft="Entwurf: 35 Tage für alle.",
    ),
    "en": PageTexts(
        handbook_title="Handbook",
        handbook="""How we work in Team North. Ask in **#team-north** or in a page's
discussion.

- [[Leave]]
""",
        leave_title="Leave",
        leave="""- 30 days a year, part-time pro rata.
- Agree on requests with the team two weeks ahead.
""",
        draft="Draft: 35 days for everyone.",
    ),
}
HANDBOOK = TEXTS["de"].handbook
LEAVE = TEXTS["de"].leave


async def build(
    anna: httpx.AsyncClient, space_id: str, *, locale: Locale = "de"
) -> tuple[str, str]:
    """Anna writes both pages; returns the ids of the handbook and the leave page."""
    texts = TEXTS[locale]
    pages = f"/api/spaces/{space_id}/pages"
    handbook = await call(
        anna, "POST", pages, {"title": texts.handbook_title, "content_md": texts.handbook}
    )
    publish = {"version": handbook["version"]}
    await call(anna, "POST", f"/api/pages/{handbook['id']}/publish", publish)
    leave = await call(
        anna,
        "POST",
        pages,
        {"title": texts.leave_title, "content_md": texts.leave, "parent_id": handbook["id"]},
    )
    page_id = str(leave["id"])
    publish = {"version": leave["version"]}
    leave = await call(anna, "POST", f"/api/pages/{page_id}/publish", publish)
    edit = {"content_md": f"{texts.leave}\n{texts.draft}\n", "version": leave["version"]}
    leave = await call(anna, "PATCH", f"/api/pages/{page_id}", edit)
    restore = {"version": leave["version"]}
    await call(anna, "POST", f"/api/pages/{page_id}/versions/1/restore", restore)
    return str(handbook["id"]), page_id
