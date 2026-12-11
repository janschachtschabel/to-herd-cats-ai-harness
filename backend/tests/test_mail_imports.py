"""Mail's libraries each stay behind one boundary (plan M11, tech stack), in `app` and
in `scripts` alike: `email` only in the package `modules/mail/mime` and the reader's
child `modules/mail/mime_child.py`, `html.parser` only in `core/html_text.py`,
`imaplib` and `smtplib` only in `modules/mail/wire/` (Tasks 9a to 9c)."""

import ast
from pathlib import Path

import app
import scripts

MIME = Path("app/modules/mail/mime")
WIRE = Path("app/modules/mail/wire")
# `email.message.Message` names the type `importlib.metadata` gives for an installed
# package's metadata; the script never reads a mail.
EMAIL_ELSEWHERE = {Path("scripts/check_licenses.py")}


def _imports(path: Path) -> set[str]:
    found: set[str] = set()
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Import):
            found |= {alias.name for alias in node.names}
        elif isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
            found.add(node.module)
            found |= {f"{node.module}.{alias.name}" for alias in node.names}
    return found


def _importers(wanted: str) -> set[Path]:
    """Every file of `app` and `scripts` that imports `wanted` (a module or a module
    inside it), relative to `app`'s parent."""
    root = Path(app.__file__).parent
    return {
        path.relative_to(root.parent)
        for top in (root, Path(scripts.__file__).parent)
        for path in sorted(top.rglob("*.py"))
        if any(name == wanted or name.startswith(wanted + ".") for name in _imports(path))
    }


def test_only_the_mime_package_imports_email() -> None:
    found = _importers("email")
    outside = {path for path in found if MIME not in path.parents} - EMAIL_ELSEWHERE
    assert outside == set()
    assert {MIME / "reading.py", MIME / "writing.py", MIME / "prepass.py"} <= found


def test_only_html_text_imports_the_html_parser() -> None:
    assert _importers("html.parser") == {Path("app/core/html_text.py")}


def test_only_the_wire_imports_imap_and_smtp() -> None:
    for library in ("imaplib", "smtplib", "poplib"):
        assert {path for path in _importers(library) if WIRE not in path.parents} == set()
    assert WIRE / "imap_session.py" in _importers("imaplib")
    assert WIRE / "smtp_session.py" in _importers("smtplib")


def test_the_readers_child_imports_nothing_heavy() -> None:
    """The child starts for every mail read: no settings, database or web framework."""
    child = Path(app.__file__).parent / "modules/mail/mime_child.py"
    imported = _imports(child)
    assert not any(
        name.startswith(
            ("app.core.config", "app.core.db", "app.core.errors", "fastapi", "sqlalchemy")
        )
        for name in imported
    )
    for path in sorted((Path(app.__file__).parent / "modules/mail/mime").glob("*.py")):
        assert not any(
            name.startswith(
                ("app.core.config", "app.core.db", "app.core.errors", "fastapi", "sqlalchemy")
            )
            for name in _imports(path)
        ), path
