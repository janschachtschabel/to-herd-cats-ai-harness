"""HTML files as attachments (plan M5 rest, decision 3, Task 2; F-A confirmed by Jan on
18 Dec 2026): accepted only as text that begins like an HTML document and is named
`.html`/`.htm`, and never served as HTML: always `application/octet-stream`, always
`attachment`, `nosniff` and a sandboxing CSP, also when `?inline=1` is asked."""

import io
import zipfile
from typing import Any

import pytest
from httpx import AsyncClient

from app.modules.wiki import filetypes
from tests.factories_wiki import Wiki, new_page

PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 64
PAGE = b"<!doctype html><html><head><title>x</title></head><body><script>alert(1)</script></body></html>"


async def _upload(client: AsyncClient, page: dict[str, Any], filename: str, data: bytes) -> Any:
    return await client.post(
        f"/api/pages/{page['id']}/attachments",
        params={"filename": filename},
        content=data,
        headers={"Content-Type": "text/html"},
    )


def _error(r: Any, status: int, code: str) -> None:
    assert r.status_code == status, r.text
    assert r.json()["error"]["code"] == code


@pytest.mark.parametrize(
    ("name", "data"),
    [
        ("seite.html", PAGE),
        ("seite.htm", b"<html><body>x</body></html>"),
        ("SEITE.HTML", b"\xef\xbb\xbf  \n\t<!DOCTYPE HTML PUBLIC><p>x</p>"),
        ("kopf.html", b"<head><meta charset='utf-8'></head>"),
        ("rumpf.html", b"<BODY>Hallo</BODY>"),
    ],
)
async def test_an_html_document_is_accepted(wiki: Wiki, name: str, data: bytes) -> None:
    page = await new_page(wiki.editor, wiki.space_id, "Dateien")
    r = await _upload(wiki.editor, page, name, data)
    assert r.status_code == 201, r.text
    assert r.json()["mime"] == "text/html"
    listed = (await wiki.editor.get(f"/api/pages/{page['id']}/attachments")).json()["items"]
    assert [a["mime"] for a in listed] == ["text/html"]


async def test_an_html_file_is_only_ever_downloaded(wiki: Wiki) -> None:
    page = await new_page(wiki.editor, wiki.space_id, "Dateien")
    body = (await _upload(wiki.editor, page, "seite.html", PAGE)).json()
    for params in ({}, {"inline": 1}, {"inline": "true"}):
        r = await wiki.editor.get(body["url"], params=params)
        assert r.status_code == 200 and r.content == PAGE
        assert r.headers["content-type"] == "application/octet-stream"
        assert r.headers["content-disposition"].startswith("attachment;")
        assert r.headers["x-content-type-options"] == "nosniff"
        policy = r.headers["content-security-policy"]
        assert "sandbox" in policy and "default-src 'none'" in policy
        assert "text/html" not in r.headers["content-type"]


async def test_html_under_another_name_is_a_mismatch(wiki: Wiki) -> None:
    page = await new_page(wiki.editor, wiki.space_id, "Dateien")
    for name in ("bild.png", "notiz.txt", "notiz.md", "liste.csv", "daten.json", "seite"):
        _error(await _upload(wiki.editor, page, name, PAGE), 415, "attachment.type_mismatch")


async def test_a_png_named_like_a_page_is_a_mismatch(wiki: Wiki) -> None:
    page = await new_page(wiki.editor, wiki.space_id, "Dateien")
    _error(await _upload(wiki.editor, page, "seite.html", PNG), 415, "attachment.type_mismatch")


@pytest.mark.parametrize(
    "data",
    [
        b'<svg xmlns="http://www.w3.org/2000/svg"><script>alert(1)</script></svg>',
        b'<?xml version="1.0"?><html xmlns="http://www.w3.org/1999/xhtml"></html>',
        b"<script>alert(1)</script><html></html>",
        b"<iframe src='https://example.org'></iframe>",
        b"<!DOCTYPE svg PUBLIC '-//W3C//DTD SVG 1.1//EN'><svg/>",
        b"<!-- a comment first --><html></html>",
        b"<header>no document</header>",
        b"<htmlx>no document</htmlx>",
        b"Some text first\n<html><script>alert(1)</script>",
    ],
)
async def test_markup_that_is_no_html_document_stays_refused(wiki: Wiki, data: bytes) -> None:
    page = await new_page(wiki.editor, wiki.space_id, "Dateien")
    for name in ("x.html", "x.htm", "x.txt"):
        _error(await _upload(wiki.editor, page, name, data), 415, "attachment.type_not_allowed")


async def test_html_that_is_no_utf8_text_is_refused(wiki: Wiki) -> None:
    page = await new_page(wiki.editor, wiki.space_id, "Dateien")
    for data in (b"<html>\x00</html>", "<html>Grüße</html>".encode("latin-1")):
        _error(await _upload(wiki.editor, page, "x.html", data), 415, "attachment.type_not_allowed")


def test_html_is_a_text_type_but_never_shown_inline() -> None:
    assert filetypes.HTML.mime == "text/html"
    assert filetypes.HTML.extensions == {"html", "htm"}
    assert not filetypes.HTML.inline
    assert filetypes.served_mime("text/html") == "application/octet-stream"
    assert filetypes.served_mime("image/svg+xml") == "application/octet-stream"
    assert filetypes.served_mime("text/plain") == "text/plain; charset=utf-8"
    assert filetypes.served_mime("image/png") == "image/png"


async def test_an_imported_archive_keeps_its_html_files_as_downloads(wiki: Wiki) -> None:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr("seite.md", "# Seite\n")
        archive.writestr("_attachments/seite/bericht.html", PAGE)
        archive.writestr("_attachments/seite/bild.svg", b"<svg/>")
    r = await wiki.admin.post(
        f"/api/spaces/{wiki.space_id}/import",
        content=buffer.getvalue(),
        headers={"Content-Type": "application/zip"},
    )
    assert r.status_code == 200, r.text
    assert r.json()["attachments"] == 1
    assert [s["path"] for s in r.json()["skipped"]] == ["_attachments/seite/bild.svg"]
    page = (
        await wiki.admin.get(f"/api/spaces/{wiki.space_id}/pages/by-path", params={"path": "seite"})
    ).json()
    (item,) = (await wiki.admin.get(f"/api/pages/{page['id']}/attachments")).json()["items"]
    assert item["mime"] == "text/html"
    r = await wiki.admin.get(item["url"], params={"inline": 1})
    assert r.headers["content-type"] == "application/octet-stream"
    assert r.headers["content-disposition"].startswith("attachment;")
