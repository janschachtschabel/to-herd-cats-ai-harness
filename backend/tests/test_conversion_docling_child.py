"""Docling's child process without Docling (plan M5 rest, decisions 12 and 13, task 8):
what is pure in it, that it needs none of the app's packages, and that nothing else of
the app imports Docling. What it converts is `test_conversion_docling.py`."""

import ast
import subprocess
import sys
import zipfile
from pathlib import Path

import pytest

import app
from app.modules.conversion import docling_child
from app.modules.conversion.docling_child import MAX_PAGES, TOO_LARGE, TooManyPages, runs_of

APP = Path(app.__file__).parent
PPTX = "application/vnd.openxmlformats-officedocument.presentationml.presentation"
HEAVY = ("docling", "pypdfium2", "torch", "transformers")


def _slides(path: Path, count: int) -> Path:
    with zipfile.ZipFile(path, "w") as made:
        for number in range(1, count + 1):
            made.writestr(f"ppt/slides/slide{number}.xml", "<x/>")
    return path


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


def test_a_presentation_of_too_many_slides_is_refused_before_docling_opens_it(
    tmp_path: Path,
) -> None:
    with pytest.raises(TooManyPages):
        docling_child.convert_office(_slides(tmp_path / "f.pptx", MAX_PAGES + 1))


def test_the_child_needs_the_standard_library_alone_and_says_too_large(tmp_path: Path) -> None:
    """`-S`: an interpreter without any installed package, as Docling's environment holds
    none of the app's."""
    path = _slides(tmp_path / "f.pptx", MAX_PAGES + 1)
    args = [str(4 * 1024**3), "1000", "1", str(tmp_path), PPTX, str(path)]
    ended = subprocess.run(
        [sys.executable, "-S", "-E", "-s", "-m", docling_child.__name__, *args],
        cwd=APP.parent,
        capture_output=True,
        check=False,
    )
    assert (ended.returncode, ended.stdout) == (TOO_LARGE, b""), ended.stderr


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
