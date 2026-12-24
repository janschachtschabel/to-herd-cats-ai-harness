"""Review of M5 rest task 4 (fresh reviewer): proofs of its findings. Each test fails
on `71d5280` and should pass once the finding is fixed."""

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.models_base import utcnow
from app.modules.conversion.registry import Markdown
from app.modules.wiki import conversion_outcome
from tests.factories_conversion import conversion_of, uploaded
from tests.factories_wiki import Wiki, new_page, publish
from tests.test_conversion_search_fit import compounds


async def test_ra4_1_a_done_file_whose_text_passes_the_pages_search_vector_is_no_500(
    wiki: Wiki, session: AsyncSession
) -> None:
    """RA4-1: a file converted `done` (the worker fits its own search column, review
    RA3-1) whose text, within a page's 200,000 characters, passes PostgreSQL's 1 MiB of
    a full-text vector: the preview gives it, but "Als Seite anlegen" inserts it as a
    page, whose `search_tsv` is generated over the whole text, and answers 500
    `internal`. It must make the page, or refuse with a code of its own."""
    page = await publish(wiki.editor, await new_page(wiki.editor, wiki.space_id, "Quelle"))
    body = await uploaded(wiki.editor, page, "zeichen.txt", b"Hallo\n")
    row = await conversion_of(session, body["id"])
    assert row is not None
    await conversion_outcome.done(session, row, Markdown(compounds(), False), utcnow())
    preview = await wiki.editor.get(f"/api/attachments/{body['id']}/markdown")
    assert preview.status_code == 200 and preview.json()["state"] == "done"

    made = await wiki.editor.post(
        f"/api/attachments/{body['id']}/page", json={"space_id": wiki.space_id}
    )

    assert made.status_code != 500, made.text
    if made.status_code != 201:
        assert made.status_code in (409, 413, 422)
        assert made.json()["error"]["code"].startswith(("attachment.", "page."))
