"""Hostile files for the converters (plan M5 rest, Review Focus 2): each shape aims at
one place where converting could do more work than its bytes, recurse, or keep more
than a page holds. `SHAPES` maps a name to its MIME type and a builder of about `size`
bytes; `SIZE` is 5 MiB, the default of `HERD_CONVERT_MAX_BYTES`."""

import random
from collections.abc import Callable

SIZE = 5 * 1024 * 1024
MIB = 1024 * 1024


def _fill(unit: bytes, size: int) -> bytes:
    return unit * max(1, size // len(unit))


def html_nested_200(size: int) -> bytes:
    block = b"<div>" * 200 + b"tief" + b"</div>" * 200
    return b"<!doctype html><html><body>" + _fill(block, size) + b"</body></html>"


def html_million_empty(size: int) -> bytes:
    return b"<html><body>" + _fill(b"<i></i>", size) + b"</body></html>"


def html_deep_unclosed(size: int) -> bytes:
    return b"<html><body>" + _fill(b"<div>", size)


def html_one_line(size: int) -> bytes:
    return b"<html><body><p>" + _fill(b"wort ", size) + b"</p></body></html>"


def text_one_line(size: int) -> bytes:
    return _fill(b"a", size)


def text_short_lines(size: int) -> bytes:
    return _fill(b"a\n", size)


def text_paragraphs(size: int) -> bytes:
    return _fill(b"- a\n\n", size)


def text_controls(size: int) -> bytes:
    controls = bytes(c for c in range(1, 32) if c not in (9, 10)) + b"\x7f"
    return _fill(controls, size)


def text_invalid_utf8(size: int) -> bytes:
    return _fill(b"\xff\xfe\xc3\x28\xa0\xa1", size)


def text_binary(size: int) -> bytes:
    return random.Random(5).randbytes(size)


def markdown_one_line(size: int) -> bytes:
    return _fill(b"*", size)


def markdown_short_lines(size: int) -> bytes:
    return _fill(b"#\n", size)


def markdown_data_reference(size: int) -> bytes:
    return (
        b"# Bild\n\n[bild]: data:image/png;base64,"
        + b"A" * (4 * MIB)
        + b"\n"
        + b"x" * (size - 4 * MIB - 40)
    )


def markdown_raw_html(size: int) -> bytes:
    return _fill(b"<script>alert(1)</script><img src=https://evil.example/x>\n", size)


def csv_field_5mib(size: int) -> bytes:
    return b'"' + _fill(b"x", size) + b'"\n'


def csv_million_columns(size: int) -> bytes:
    return _fill(b"a,", size) + b"\n"


def csv_million_cells(size: int) -> bytes:
    return _fill(b"1,2,3,4,5,6,7,8,9,0\n", size)


def csv_newlines_in_quotes(size: int) -> bytes:
    return b'"' + _fill(b"\n", size) + b'"\n'


def csv_short_rows(size: int) -> bytes:
    return _fill(b"\n", size) + b"a,b\n"


SHAPES: dict[str, tuple[str, Callable[[int], bytes]]] = {
    "html_nested_200": ("text/html", html_nested_200),
    "html_million_empty": ("text/html", html_million_empty),
    "html_deep_unclosed": ("text/html", html_deep_unclosed),
    "html_one_line": ("text/html", html_one_line),
    "text_one_line": ("text/plain", text_one_line),
    "text_short_lines": ("text/plain", text_short_lines),
    "text_paragraphs": ("text/plain", text_paragraphs),
    "text_controls": ("text/plain", text_controls),
    "text_invalid_utf8": ("text/plain", text_invalid_utf8),
    "text_binary": ("text/plain", text_binary),
    "markdown_one_line": ("text/markdown", markdown_one_line),
    "markdown_short_lines": ("text/markdown", markdown_short_lines),
    "markdown_data_reference": ("text/markdown", markdown_data_reference),
    "markdown_raw_html": ("text/markdown", markdown_raw_html),
    "csv_field_5mib": ("text/csv", csv_field_5mib),
    "csv_million_columns": ("text/csv", csv_million_columns),
    "csv_million_cells": ("text/csv", csv_million_cells),
    "csv_newlines_in_quotes": ("text/csv", csv_newlines_in_quotes),
    "csv_short_rows": ("text/csv", csv_short_rows),
}
