"""The demo's files (plan M5 rest Task 7, Step 2): Anna hangs a CSV table and a text
file at the page "Urlaub" through the public API, as the browser uploads them; both are
of a type the worker converts, so each carries a conversion (queued until a worker
takes it), and the seed's last line names them.
Something to search for besides (Task 13): a word of the text file, which finds it with
or without the embedding model, and a question in other words than the page and the
file, which only the search by meaning answers."""

from pathlib import Path
from typing import Any

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.demo import pages as demo_pages
from app.demo import summary as demo_summary
from app.demo.api import Locale
from tests.factories_conversion import converted
from tests.test_demo_seed import _get, demo  # noqa: F401 -- the fixture


async def test_the_leave_page_carries_a_table_and_a_text_file(demo: dict[str, Any]) -> None:  # noqa: F811
    seeded, clara = demo["seeded"], demo["clients"]["clara"]
    found = await _get(clara, f"/api/pages/{seeded.page_id}/attachments", limit=100)
    texts = demo_pages.TEXTS["de"]
    by_name = {item["filename"]: item for item in found["items"]}
    assert set(by_name) == {texts.table_name, texts.note_name}
    assert [by_name[name]["id"] for name in (texts.table_name, texts.note_name)] == list(
        seeded.files
    )
    assert by_name[texts.table_name]["mime"] == "text/csv"
    assert by_name[texts.note_name]["mime"] == "text/plain"
    for item in by_name.values():
        assert item["conversion"]["state"] == "queued"
        assert item["size"] > 0


async def test_the_files_hold_what_the_table_says(demo: dict[str, Any]) -> None:  # noqa: F811
    seeded, anna = demo["seeded"], demo["clients"]["anna"]
    texts = demo_pages.TEXTS["de"]
    response = await anna.get(f"/api/attachments/{seeded.files[0]}")
    assert response.status_code == 200
    assert response.content == texts.table.encode()


async def test_the_last_line_names_the_files(demo: dict[str, Any]) -> None:  # noqa: F811
    line = demo_summary.line(demo["seeded"], calendar_stub=None, totp_file=None)
    assert ", 2 files at the page Urlaub" in line
    assert demo_summary.line(demo["seeded"], calendar_stub=None, totp_file=Path("x")) != ""


async def test_the_word_finds_the_file_and_the_question_nothing_by_words(
    demo: dict[str, Any],  # noqa: F811
    session: AsyncSession,
) -> None:
    seeded, clara = demo["seeded"], demo["clients"]["clara"]
    texts = demo_pages.TEXTS["de"]
    await converted(session, seeded.files[1], texts.note)
    by_word = await _get(clara, "/api/search", q=texts.word, types="file")
    assert [hit["filename"] for hit in by_word["items"]] == [texts.note_name]
    assert (await _get(clara, "/api/search", q=texts.question))["items"] == []


@pytest.mark.parametrize("locale", ["de", "en"])
def test_the_question_shares_no_telling_word_with_its_answers(locale: Locale) -> None:
    texts = demo_pages.TEXTS[locale]
    answers = f"{texts.leave_title} {texts.leave} {texts.note} {texts.note_name}".lower()
    telling = [word for word in texts.question.lower().strip("?").split() if len(word) > 6]
    assert telling and not [word for word in telling if word in answers]
    assert texts.word.lower() in texts.note.lower()


async def test_the_last_line_names_what_to_search_for(demo: dict[str, Any]) -> None:  # noqa: F811
    line = demo_summary.line(demo["seeded"], calendar_stub=None, totp_file=None)
    texts = demo_pages.TEXTS["de"]
    assert f'search "{texts.word}"' in line and f'"{texts.question}"' in line
