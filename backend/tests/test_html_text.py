"""HTML as text and as Markdown (plan M11 decisions 10 and 12, Task 8): `html.parser`
only, counted nodes and depth, dropped elements, links only `https`/`http`/`mailto`,
no raw HTML in what comes out."""

import sys
from types import FrameType

from app.core import html_text

HOSTILE = """<html><head><title>Secret title</title>
<meta http-equiv="refresh" content="0;url=https://evil.example/">
<style>body { color: red }</style><script>alert('x')</script></head>
<body onload="steal()"><h1 onclick="x()">Hello</h1>
<p>First <b>bold</b> and <i>it</i> &amp; more.</p>
<img src="https://track.example/pixel.gif" alt="tracking pixel">
<form action="https://evil.example/login"><input name="pw" value="hunter2">
<button>Send password</button></form>
<template><p>hidden template</p></template><svg><text>svg text</text></svg>
<a href="https://example.org/doc">the doc</a>
<a href="javascript:alert(1)">click me</a>
<a href="mailto:anna@example.org">Anna</a>
<ul><li>one</li><li>two</li></ul>
<p>&lt;script&gt;not code&lt;/script&gt;</p>
</body></html>"""

GONE = (
    "Secret title",
    "evil.example",
    "color: red",
    "alert",
    "steal",
    "track.example",
    "tracking pixel",
    "hunter2",
    "Send password",
    "hidden template",
    "svg text",
    "javascript",
    "onclick",
)


def test_html_with_script_style_and_event_handlers_becomes_plain_text_and_markdown() -> None:
    text = html_text.to_text(HOSTILE, limit=10_000)
    assert not text.truncated
    for word in GONE:
        assert word not in text.text, word
    assert "Hello" in text.text and "First bold and it & more." in text.text
    assert "the doc (https://example.org/doc)" in text.text
    assert "Anna (mailto:anna@example.org)" in text.text
    assert "one" in text.text and "two" in text.text
    assert "<script>not code</script>" in text.text  # text as text, shown as text

    markdown = html_text.to_markdown(HOSTILE, limit=10_000)
    for word in GONE:
        assert word not in markdown.text, word
    assert "# Hello" in markdown.text
    assert "**bold**" in markdown.text and "_it_" in markdown.text
    assert "[the doc](<https://example.org/doc>)" in markdown.text
    assert "- one" in markdown.text and "- two" in markdown.text
    assert "<script>" not in markdown.text  # no raw HTML: escaped
    assert "&lt;script&gt;not code&lt;/script&gt;" in markdown.text


def test_a_javascript_link_becomes_text() -> None:
    for href in ("javascript:alert(1)", " JaVaScRiPt:x", "data:text/html,x", "vbscript:x", "//x"):
        html = f'<a href="{href}">click</a>'
        assert html_text.to_text(html, limit=100).text == "click"
        assert html_text.to_markdown(html, limit=100).text == "click"


def test_text_and_markdown_cut_at_their_limit() -> None:
    html = "<p>" + "word " * 1000 + "</p>"
    text = html_text.to_text(html, limit=100)
    assert text.truncated and len(text.text) <= 100
    markdown = html_text.to_markdown(html, limit=100)
    assert markdown.truncated and len(markdown.text) <= 100


def test_preformatted_text_keeps_its_lines() -> None:
    html = "<pre>a  b\n  c</pre><p>x   y</p>"
    assert html_text.to_text(html, limit=100).text == "a  b\n  c\n\nx y"
    markdown = html_text.to_markdown(html, limit=100).text
    assert "```\na  b\n  c\n```" in markdown


def test_a_fence_is_longer_than_any_backticks_inside() -> None:
    markdown = html_text.to_markdown("<pre>```\nx</pre>", limit=100).text
    assert markdown.startswith("````\n```\nx\n````")


def _calls(function: object, *args: object, **kwargs: object) -> int:
    count = 0

    def note(frame: FrameType, event: str, arg: object) -> None:
        nonlocal count
        if event == "call":
            count += 1

    sys.setprofile(note)
    try:
        function(*args, **kwargs)  # type: ignore[operator]
    finally:
        sys.setprofile(None)
    return count


def test_deep_or_huge_html_is_cut_by_count() -> None:
    deep = "<div>" * 100_000 + "x" + "</div>" * 100_000
    found = html_text.to_text(deep, limit=500_000)
    assert found.truncated
    wide = "<b>x</b>" * 300_000
    found = html_text.to_markdown(wide, limit=10_000_000)
    assert found.truncated
    # Each stops after a fixed count of nodes, not after its bytes.
    assert _calls(html_text.to_text, deep, limit=500_000) < 3_000_000
    assert _calls(html_text.to_markdown, wide, limit=10_000_000) < 6_000_000


def test_unclosed_paragraphs_do_not_count_as_depth() -> None:
    html = "<p>x" * 1000
    found = html_text.to_text(html, limit=100_000)
    assert not found.truncated and found.text.count("x") == 1000


def test_a_wide_table_row_costs_its_cells_once() -> None:
    """Review R8-5: 99,000 cells (just under `MAX_NODES`) in one row, each judged by
    a count of what the row wrote, never by joining the row again."""
    html = "<table><tr>" + "<td>a" * 99_000
    for convert in (html_text.to_text, html_text.to_markdown):
        found = convert(html, limit=1_000_000)
        assert not found.truncated
        assert found.text.startswith("a | a | a") and found.text.count("a") == 99_000
        assert _calls(convert, html, limit=1_000_000) < 3_000_000
    assert html_text.to_text("<table><tr><td> </td><td>b</td></tr></table>", limit=99).text == "b"


FENCED = (  # (HTML, the first line, the containers' prefix of every other line)
    ("<ul><li><pre>x\n&lt;img src=x&gt;\n\n[c](javascript:x)</pre></li></ul>", "- ```", "  "),
    ("<ol><li>a<pre>p\n\nq</pre></li></ol>", "1. a", "   "),
    ("<blockquote><pre>a\n\n&lt;script&gt;</pre></blockquote>", "> ```", "> "),
    ("<blockquote><ul><li><pre>p\n\nq</pre></li></ul></blockquote>", "> - ```", ">   "),
    ("<ul><li>a<ul><li>b<pre>c\n\nd</pre></li></ul></li></ul>", "- a", "    "),
)


def test_a_fence_keeps_its_containers_prefix_on_every_line() -> None:
    """Review R8-8: preformatted text in a list item or a quote never leaves it, so
    nothing in it is read as Markdown again: every line of the fence carries the
    containers' prefix (a blank one without its trailing spaces) and it closes."""
    for html, first, prefix in FENCED:
        lines = html_text.to_markdown(html, limit=10_000).text.split("\n")
        assert lines[0] == first, lines
        opening = next(n for n, line in enumerate(lines) if line.endswith("```"))
        closing = next(n for n in range(opening + 1, len(lines)) if lines[n].endswith("```"))
        assert lines[closing] == prefix + "```", lines
        for line in lines[opening + 1 : closing]:
            assert line.startswith(prefix) or line == prefix.rstrip(), lines


def test_a_fence_cut_at_the_limit_still_runs_to_the_end() -> None:
    html = "<ul><li><pre>" + "line\n" * 1_000 + "</pre></li></ul><p>[x](javascript:y)</p>"
    markdown = html_text.to_markdown(html, limit=500)
    assert markdown.truncated
    lines = markdown.text.split("\n")
    assert lines[0] == "- ```" and all(line.startswith("  ") for line in lines[1:])


def test_no_lone_surrogate_leaves_html_text() -> None:
    """Review R8-7: text and a link's address alike."""
    html = '<p>a\ud800b</p><a href="https://x.example/\udc80p">l\udfff</a><pre>\ud800</pre>'
    for convert in (html_text.to_text, html_text.to_markdown):
        convert(html, limit=1_000).text.encode("utf-8")
