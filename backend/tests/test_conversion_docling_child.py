"""Docling's child process without Docling (plan M5 rest, decisions 12 and 13, task 8):
what is pure in it, that it needs none of the app's packages, and that nothing else of
the app imports Docling. What it converts is `test_conversion_docling.py`."""

import ast
import os
import subprocess
import sys
import types
from pathlib import Path

import pytest

import app
from app.modules.conversion import docling_child
from app.modules.conversion.docling_child import (
    MAX_PAGES,
    TOO_LARGE,
    Pages,
    TooManyPages,
    runs_of,
)
from app.modules.conversion.texts import Markdown

APP = Path(app.__file__).parent
PPTX = "application/vnd.openxmlformats-officedocument.presentationml.presentation"
HEAVY = ("docling", "openpyxl", "pptx", "pypdfium2", "torch", "transformers")


@pytest.mark.parametrize(
    ("scanned", "runs"),
    [
        ([], []),
        ([False, False], [(False, 1, 2)]),
        ([True], [(True, 1, 1)]),
        ([False, True, True, False], [(False, 1, 1), (True, 2, 3), (False, 4, 4)]),
    ],
)
def test_neighbouring_pages_of_one_kind_are_one_run(
    scanned: list[bool], runs: list[tuple[bool, int, int]]
) -> None:
    assert runs_of(scanned) == runs


class _Library(types.ModuleType):
    """Stands in for python-pptx and openpyxl, which are Docling's environment's."""

    def __init__(self, count: int) -> None:
        super().__init__("library")
        held = types.SimpleNamespace(slides=range(count), sheetnames=["x"] * count)
        self.Presentation = lambda path: held
        self.load_workbook = lambda path, *, read_only: held


@pytest.mark.parametrize(("name", "module"), [("f.pptx", "pptx"), ("f.xlsx", "openpyxl")])
def test_too_many_slides_or_sheets_are_refused_before_docling_opens_them(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, name: str, module: str
) -> None:
    """Review RA8-11: as many as the library reads, not as many as parts of a usual name."""
    monkeypatch.setitem(sys.modules, module, _Library(MAX_PAGES + 1))
    with pytest.raises(TooManyPages):
        docling_child.convert_office(tmp_path / name)
    monkeypatch.setitem(sys.modules, module, _Library(MAX_PAGES))
    assert docling_child._count(tmp_path / name) == MAX_PAGES


def test_too_many_pages_are_said_by_the_exit_status(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    def refused(*args: object, **kwargs: object) -> Markdown:
        raise TooManyPages

    monkeypatch.setattr(docling_child, "_hold_in", lambda *args: None)
    monkeypatch.setattr(docling_child, "convert", refused)
    monkeypatch.setattr(os, "dup2", lambda *args: None)  # the test keeps its own stdout
    args = ["1", "1000", "1", str(tmp_path), PPTX, str(tmp_path / "f.pptx")]
    assert docling_child.main(args) == TOO_LARGE


def test_the_child_starts_with_the_standard_library_alone() -> None:
    """`-S`: an interpreter without any installed package, as Docling's environment holds
    none of the app's."""
    ended = subprocess.run(
        [sys.executable, "-S", "-E", "-s", "-c", f"import {docling_child.__name__}"],
        cwd=APP.parent,
        capture_output=True,
        check=False,
    )
    assert ended.returncode == 0, ended.stderr


class _Converter:
    """Docling, failing on the runs that begin with one of `broken`."""

    def __init__(self, broken: set[int]) -> None:
        self.broken = broken

    def convert(self, path: Path, *, page_range: tuple[int, int]) -> Markdown:
        if page_range[0] in self.broken:
            raise RuntimeError("a page nobody can read")
        return Markdown(f"Seite {page_range[0]}", False)


@pytest.mark.parametrize(
    ("broken", "text", "whole"),
    [
        (set(), "Seite 1\n\nSeite 3\n\nSeite 4", True),
        ({3}, "Seite 1\n\nSeite 4", False),
        ({1, 4}, "Seite 3", False),
        ({1, 3, 4}, None, False),
    ],
)
def test_a_run_of_pages_that_fails_costs_no_other(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, broken: set[int], text: str | None, whole: bool
) -> None:
    """Review RA8-14: one scan nobody can read must not lose the report around it."""
    runs = [(False, 1, 2), (True, 3, 3), (False, 4, 9)]
    monkeypatch.setattr(docling_child, "pdf_pages", lambda path, *, ocr: Pages(runs, {}))
    monkeypatch.setattr(docling_child, "_pdf_converter", lambda models, *, ocr: _Converter(broken))
    monkeypatch.setattr(docling_child, "_markdown", lambda result: result)
    if text is None:
        with pytest.raises(RuntimeError):
            docling_child.convert_pdf(tmp_path / "f.pdf", tmp_path, ocr=True)
        return
    found = docling_child.convert_pdf(tmp_path / "f.pdf", tmp_path, ocr=True)
    assert (found.text, found.truncated) == (text, not whole)


class _Read:
    """A conversion of the scanned pages 2 and 3, by page as Docling exports it."""

    status = "success"
    assembled = types.SimpleNamespace(elements=[])

    def __init__(self, texts: dict[int, str]) -> None:
        self.document = types.SimpleNamespace(
            tables=[], export_to_markdown=lambda *, page_no, image_placeholder: texts[page_no]
        )


@pytest.mark.parametrize(
    ("recognised", "text"),
    [
        (
            {2: "Eingegangen am 12.03.2026\n\nDer Brief", 3: "Seite drei"},
            "Eingegangen am 12.03.2026\n\nDer Brief\n\nSeite drei",
        ),
        ({2: "Der Br", 3: "Seite drei"}, "Eingegangen am 12.03.2026\n\nDer Br\n\nSeite drei"),
        ({2: "", 3: "Seite drei"}, "Eingegangen am 12.03.2026\n\nSeite drei"),
        (None, "Eingegangen am 12.03.2026"),
    ],
)
def test_a_stamped_scan_never_says_less_than_its_stamp(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, recognised: dict[int, str] | None, text: str
) -> None:
    """Review M5 MB5-3: OCR reads the page, and what the file itself said of it stays
    where OCR read less, or nothing at all."""

    class Converter:
        def convert(self, path: Path, *, page_range: tuple[int, int]) -> _Read:
            assert page_range == (2, 3)
            if recognised is None:
                raise RuntimeError("a scan nobody can read")
            return _Read(recognised)

    pages = Pages([(True, 2, 3)], {2: "Eingegangen am 12.03.2026\n"})
    monkeypatch.setattr(docling_child, "pdf_pages", lambda path, *, ocr: pages)
    monkeypatch.setattr(docling_child, "_pdf_converter", lambda models, *, ocr: Converter())
    monkeypatch.setattr(docling_child, "_is_success", lambda result: True)
    found = docling_child.convert_pdf(tmp_path / "f.pdf", tmp_path, ocr=True)
    assert (found.text, found.truncated) == (text, recognised is None)


def _imported(tree: ast.AST) -> set[str]:
    found: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            found |= {alias.name.split(".")[0] for alias in node.names}
        elif isinstance(node, ast.ImportFrom) and node.module and not node.level:
            found.add(node.module.split(".")[0])
    return found


def test_only_the_child_imports_docling_and_only_while_converting() -> None:
    for path in sorted(APP.rglob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        if path.name == "docling_child.py":
            assert _imported(tree) >= {"docling", "pypdfium2"}
            top = ast.Module([n for n in tree.body if not isinstance(n, ast.FunctionDef)], [])
            assert not _imported(top) & set(HEAVY)
        else:
            assert not _imported(tree) & set(HEAVY), path
