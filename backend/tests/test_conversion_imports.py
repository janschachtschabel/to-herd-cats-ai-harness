"""The converters stay pure (plan M5 rest, Global Constraints): nothing under
`modules/conversion` imports SQLAlchemy, the database or Drive, so its child process
starts light and the worker's register never pulls in a provider. Relative imports are
resolved against the module's package (review M5 RA1-5); what a real child loads is
`test_conversion_fixes.test_the_childs_interpreter_loads_no_database_settings_or_drive`."""

import ast
from pathlib import Path

import app

CONVERSION = Path(app.__file__).parent / "modules/conversion"
REFUSED = (
    "sqlalchemy",
    "app.core.db",
    "app.core.config",
    "app.modules.drive",
    "app.modules.wiki",
    "fastapi",
)


PACKAGE = "app.modules.conversion"


def _imports(source: str, package: str = PACKAGE) -> set[str]:
    """Every module named, a relative one resolved against `package` (the module's own),
    `from x import y` also as `x.y` (it may be a module)."""
    found: set[str] = set()
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Import):
            found |= {alias.name for alias in node.names}
        elif isinstance(node, ast.ImportFrom):
            parts = package.split(".")
            base = parts[: len(parts) - node.level + 1] if node.level else []
            module = ".".join([*base, *([node.module] if node.module else [])])
            found.add(module)
            found |= {f"{module}.{alias.name}" for alias in node.names}
    return found


def test_relative_imports_are_resolved() -> None:
    assert "app.modules.drive.takeover" in _imports("from ..drive import takeover")
    assert "app.modules.wiki.models" in _imports("from ..wiki.models import Page")
    assert "app.core.db" in _imports("from ...core import db")
    assert "app.modules.conversion.texts" in _imports("from . import texts")


def test_conversion_imports_no_database_and_no_drive() -> None:
    files = sorted(CONVERSION.glob("*.py"))
    assert {p.name for p in files} >= {"registry.py", "texts.py", "tables.py", "child.py"}
    for path in files:
        names = _imports(path.read_text(encoding="utf-8"))
        assert not any(name.startswith(REFUSED) for name in names), path
