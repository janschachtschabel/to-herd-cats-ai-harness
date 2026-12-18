"""The demo's files (plan M5 rest Task 7, Step 2): Anna hangs a CSV table and a text
file at the page "Urlaub" through the public API, as the browser uploads them; both are
of a type the worker converts, so each carries a conversion (queued until a worker
takes it), and the seed's last line names them."""

from pathlib import Path
from typing import Any

from app.demo import pages as demo_pages
from app.demo import summary as demo_summary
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
