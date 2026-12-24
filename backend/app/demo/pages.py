"""The demo's two wiki pages (M2), through the public API: "Handbuch" ("Handbook") and
below it "Urlaub" ("Leave"), both published; the second is changed and restored, so
its discussion gets three system entries (created, published, version restored). At
"Urlaub" hang two files the worker turns into Markdown (plan M5 rest Task 7): a CSV
table and a text file, uploaded as the browser uploads them.

To try the search (Task 13): `word` finds the text file by its words; `question` asks
for the page and the file in other words, so only the search by meaning (the embedding
model, `docs/AI.md`) finds them. Neither stands on a page, or the words would find it."""

import asyncio
from dataclasses import dataclass

import httpx

from app.demo.api import LIMITED_TRIES, DemoFailed, Locale, call


@dataclass(frozen=True)
class PageTexts:
    handbook_title: str
    handbook: str
    leave_title: str
    leave: str
    draft: str  # the line added and taken back by the restore
    table_name: str  # a CSV file at "Urlaub", converted into a table
    table: str
    note_name: str  # a text file at "Urlaub"
    note: str
    word: str  # finds the text file by its words, with or without the embedding model
    question: str  # shares no telling word with the page and the file that answer it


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
        table_name="urlaubsplan.csv",
        table=(
            "Name,Von,Bis,Tage\n"
            "Anna,2027-07-05,2027-07-16,10\n"
            "Ben,2027-08-02,2027-08-13,10\n"
            "Clara,2027-10-11,2027-10-15,5\n"
        ),
        note_name="checkliste-vertretung.txt",
        note=(
            "Vor dem Urlaub\n\n"
            "- Vertretung im Team abstimmen\n"
            "- Abwesenheitsnotiz einrichten\n"
            "- Offene Tickets an die Vertretung übergeben\n"
        ),
        word="Abwesenheitsnotiz",
        question="Ich möchte freinehmen: Was regle ich vorher mit den Kollegen?",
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
        table_name="leave-plan.csv",
        table=(
            "Name,From,To,Days\n"
            "Anna,2027-07-05,2027-07-16,10\n"
            "Ben,2027-08-02,2027-08-13,10\n"
            "Clara,2027-10-11,2027-10-15,5\n"
        ),
        note_name="cover-checklist.txt",
        note=(
            "Before your leave\n\n"
            "- Agree on your cover with the team\n"
            "- Set up an out-of-office note\n"
            "- Hand open tickets over to your cover\n"
        ),
        word="out-of-office",
        question="I want time off: what do I sort out with my colleagues first?",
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


async def attach_files(
    anna: httpx.AsyncClient, page_id: str, *, locale: Locale = "de"
) -> tuple[str, str]:
    """Anna uploads the table and the text file to the page; returns their ids."""
    texts = TEXTS[locale]
    table = await _upload(anna, page_id, texts.table_name, texts.table)
    note = await _upload(anna, page_id, texts.note_name, texts.note)
    return table, note


async def _upload(client: httpx.AsyncClient, page_id: str, filename: str, text: str) -> str:
    """One upload as the browser sends it (the raw bytes, the name as a parameter),
    waiting out the upload limit's 429 like `api.call`."""
    path = f"/api/pages/{page_id}/attachments"
    headers = {"Content-Type": "application/octet-stream"}
    body, params = text.encode(), {"filename": filename}
    response = await client.post(path, params=params, content=body, headers=headers)
    for _ in range(LIMITED_TRIES):
        if response.status_code != 429 or "retry-after" not in response.headers:
            break
        await asyncio.sleep(min(int(response.headers["retry-after"]), 60))
        response = await client.post(path, params=params, content=body, headers=headers)
    if response.status_code >= 300:
        code = response.json().get("error", {}).get("code") if response.content else None
        raise DemoFailed(f"POST {path}: {response.status_code} {code}")
    return str(response.json()["id"])
