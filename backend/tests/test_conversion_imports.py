"""The converters stay pure (plan M5 rest, Global Constraints): nothing under
`modules/conversion` imports SQLAlchemy, the database or Drive, so its child process
starts light and the worker's register never pulls in a provider."""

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


def _imports(path: Path) -> set[str]:
    found: set[str] = set()
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Import):
            found |= {alias.name for alias in node.names}
        elif isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
            found.add(node.module)
    return found


def test_conversion_imports_no_database_and_no_drive() -> None:
    files = sorted(CONVERSION.glob("*.py"))
    assert {p.name for p in files} >= {"registry.py", "texts.py", "tables.py", "child.py"}
    for path in files:
        assert not any(name.startswith(REFUSED) for name in _imports(path)), path
