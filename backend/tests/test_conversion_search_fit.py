"""A converted text's search column always fits (review M5 RA3-1): PostgreSQL refuses a
full-text vector over 1 MiB, which a text within the page's 200,000 characters can pass;
`conversion_outcome.done` then covers as much of the text as fits (`search_chars`)
instead of failing the write. Worst shapes: distinct short words whose German stem and
simple form differ, and hyphenated compounds of four-byte letters (the compound and
each part a lexeme; this one passes 1 MiB in the German vector alone)."""

import uuid

import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.models_base import utcnow
from app.modules.conversion.registry import Markdown
from app.modules.conversion.texts import MAX_CHARS
from app.modules.wiki import conversion_outcome
from app.modules.wiki.conversion_models import ConversionState
from tests.factories_conversion import conversion_of, uploaded
from tests.factories_wiki import Wiki, new_page
from tests.test_review_m5_task3 import dense_words

VECTOR_MAX = 1_048_575  # PostgreSQL's limit of one tsvector's lexemes, in bytes


def _cut(words: list[str]) -> str:
    joined = " ".join(words)
    return joined[: joined.rfind(" ", 0, MAX_CHARS)] if len(joined) > MAX_CHARS else joined


def compounds() -> str:
    letters = [chr(c) for c in range(0x20000, 0x2A6D0)]  # four bytes each
    return _cut([f"{u}{a}-{a}{u}" for u in "äöüß" for a in letters])


SHAPES = {
    "dense": lambda: dense_words().decode(),
    "compounds": compounds,
}


async def _row_of(wiki: Wiki, session: AsyncSession) -> uuid.UUID:
    page = await new_page(wiki.editor, wiki.space_id, f"Seite {uuid.uuid4().hex[:6]}")
    return uuid.UUID((await uploaded(wiki.editor, page, "a.txt", b"Hallo\n"))["id"])


async def _vector(session: AsyncSession, attachment_id: uuid.UUID) -> tuple[int, int, int]:
    found = (
        await session.execute(
            text(
                "SELECT search_chars, length(search_tsv), "
                "(SELECT sum(octet_length(lexeme)) FROM unnest(search_tsv)) "
                "FROM attachment_conversion WHERE attachment_id = :id"
            ),
            {"id": attachment_id},
        )
    ).one()
    return int(found[0]), int(found[1]), int(found[2])


@pytest.mark.parametrize("shape", sorted(SHAPES))
async def test_a_text_whose_vector_would_not_fit_is_done_with_a_prefix_searched(
    wiki: Wiki, session: AsyncSession, shape: str
) -> None:
    body = SHAPES[shape]()
    assert len(body) <= MAX_CHARS
    attachment_id = await _row_of(wiki, session)
    row = await conversion_of(session, attachment_id)
    assert row is not None
    await conversion_outcome.done(session, row, Markdown(body, False), utcnow())
    row = await conversion_of(session, attachment_id)
    assert row is not None and row.state == ConversionState.DONE and row.markdown == body
    chars, lexemes, size = await _vector(session, attachment_id)
    assert 0 < chars < len(body)  # the whole would not fit; a prefix does
    assert lexemes > 0 and size <= VECTOR_MAX
    first = body.split()[0].split("-")[0]
    hit = await session.scalar(
        text(
            "SELECT search_tsv @@ plainto_tsquery('simple', :w) FROM attachment_conversion "
            "WHERE attachment_id = :id"
        ),
        {"w": first, "id": attachment_id},
    )
    assert hit is True


async def test_an_ordinary_text_is_searched_whole(wiki: Wiki, session: AsyncSession) -> None:
    attachment_id = await _row_of(wiki, session)
    row = await conversion_of(session, attachment_id)
    assert row is not None
    body = "Angebot für die Werkstatt " * 2_000 + "Schlusswort"
    await conversion_outcome.done(session, row, Markdown(body, False), utcnow())
    chars, _, _ = await _vector(session, attachment_id)
    assert chars == len(body)
    hit = await session.scalar(
        text(
            "SELECT search_tsv @@ plainto_tsquery('german', 'Schlusswort') "
            "FROM attachment_conversion WHERE attachment_id = :id"
        ),
        {"id": attachment_id},
    )
    assert hit is True
