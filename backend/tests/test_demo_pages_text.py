"""The demo's pages read as a reader sees them: the page shows its title, so the text
does not begin with it again (final package Task 12, the walk's picture of "Urlaub")."""

import pytest

from app.demo import pages as demo_pages


@pytest.mark.parametrize(
    ("title", "text"), [("Handbuch", demo_pages.HANDBOOK), ("Urlaub", demo_pages.LEAVE)]
)
def test_a_demo_page_does_not_repeat_its_title(title: str, text: str) -> None:
    first = text.lstrip().splitlines()[0]
    assert first.lstrip("# ").strip() != title
