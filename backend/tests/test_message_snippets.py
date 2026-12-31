"""The start of a message in the activity view never ends within a mention or a link
(joint review since 1.4.0, D10)."""

import uuid

import pytest

from app.modules.messaging.snippets import LOADED_CHARS, SNIPPET_CHARS, start_of

MENTION = f"@[Eva Engel](user:{uuid.uuid4()})"


@pytest.mark.parametrize("token", [MENTION, "[Plan](/go/page/1)", "[[Handbuch|das Buch]]"])
@pytest.mark.parametrize("into", [1, 5, 12])
def test_a_token_across_the_cut_stays_whole(token: str, into: int) -> None:
    before = "x" * (SNIPPET_CHARS - into)
    assert start_of(f"{before}{token} und mehr") == before + token


def test_a_token_that_ends_or_begins_at_the_cut_changes_nothing() -> None:
    before = "x" * (SNIPPET_CHARS - len(MENTION))
    assert start_of(f"{before}{MENTION} und mehr") == before + MENTION
    assert start_of("y" * SNIPPET_CHARS + MENTION) == "y" * SNIPPET_CHARS


def test_what_never_closes_is_cut_as_any_text() -> None:
    text = ("z" * (SNIPPET_CHARS - 3) + "[a](" + "b" * 1000)[:LOADED_CHARS]
    assert start_of(text) == text[:SNIPPET_CHARS]
    assert start_of("kurz") == "kurz"
